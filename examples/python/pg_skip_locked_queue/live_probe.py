"""Probe a PostgreSQL job queue built on FOR UPDATE SKIP LOCKED. Author: Sandeep Belgavi.
Usage: set PG_BIN to a PostgreSQL 18 bin directory (initdb, pg_ctl), then: python live_probe.py > recorded.json
It creates a throwaway cluster in ./pg-cluster on 127.0.0.1:55451 and stops it at the end."""
from pathlib import Path
import json, os, subprocess, threading, time
import psycopg

S = Path(__file__).resolve().parent
BIN = Path(os.environ['PG_BIN'])
EXE = '.exe' if os.name == 'nt' else ''
FLAGS = {'creationflags': subprocess.CREATE_NO_WINDOW} if os.name == 'nt' else {}
CLUSTER = S / 'pg-cluster'
PORT = '55451'
URL = f'postgresql://postgres@127.0.0.1:{PORT}/postgres?connect_timeout=3'
if not CLUSTER.exists():
    subprocess.run([str(BIN / ('initdb' + EXE)), '-D', str(CLUSTER), '-U', 'postgres', '-A', 'trust', '-E', 'UTF8', '--no-locale'], check=True, capture_output=True)
subprocess.run([str(BIN / ('pg_ctl' + EXE)), '-D', str(CLUSTER), '-l', str(S / 'pg-server.log'), '-w', '-o', f'-h 127.0.0.1 -p {PORT} -c shared_buffers=16MB -c max_connections=12', 'start'],
               stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **FLAGS)

CLAIM_TX = """SELECT id, payload FROM jobs WHERE status = 'queued' ORDER BY id LIMIT 1 FOR UPDATE{skip}"""
CLAIM_LEASE = """UPDATE jobs SET status = 'running', attempts = attempts + 1, lease_until = clock_timestamp() + make_interval(secs => %s), worker = %s
WHERE id = (SELECT id FROM jobs
            WHERE status = 'queued' OR (status = 'running' AND lease_until < clock_timestamp())
            ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED)
RETURNING id, attempts, worker"""


def reset(c, n):
    c.execute('DROP TABLE IF EXISTS jobs')
    c.execute("""CREATE TABLE jobs (id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, payload text NOT NULL,
                 status text NOT NULL DEFAULT 'queued', attempts int NOT NULL DEFAULT 0, lease_until timestamptz, worker text)""")
    c.execute("CREATE INDEX jobs_claimable ON jobs (id) WHERE status IN ('queued', 'running')")
    for i in range(1, n + 1):
        c.execute('INSERT INTO jobs (payload) VALUES (%s)', (f'CASE-{1040 + i} refund check',))


def main():
    for _ in range(40):
        try:
            admin = psycopg.connect(URL, autocommit=True); break
        except psycopg.OperationalError:
            time.sleep(.5)
    else:
        raise SystemExit('server not ready')
    out = {'server_version': admin.execute('show server_version').fetchone()[0], 'isolation': admin.execute('show default_transaction_isolation').fetchone()[0]}

    # 1. Plain FOR UPDATE: B waits for A, then gets zero rows (the locked row no longer matches; LIMIT is not refilled)
    reset(admin, 3)
    a, b = psycopg.connect(URL), psycopg.connect(URL)
    ra = a.execute(CLAIM_TX.format(skip='')).fetchall()
    res = {}
    def worker_b():
        t0 = time.perf_counter(); rows = b.execute(CLAIM_TX.format(skip='')).fetchall(); res['b_rows'] = rows; res['b_wait_ms'] = round((time.perf_counter() - t0) * 1000)
    th = threading.Thread(target=worker_b); th.start(); time.sleep(1.0)
    res['b_blocked_after_1s'] = th.is_alive()
    a.execute("UPDATE jobs SET status = 'done' WHERE id = %s", (ra[0][0],)); a.commit(); th.join(); b.rollback()
    out['plain_for_update'] = {'a_claimed': [r[0] for r in ra], 'b_blocked_after_1s': res['b_blocked_after_1s'], 'b_rows_after_a_commits': [r[0] for r in res['b_rows']], 'b_wait_ms_at_least': 1000}

    # 2. SKIP LOCKED: B gets the next row at once
    reset(admin, 3)
    ra = a.execute(CLAIM_TX.format(skip=' SKIP LOCKED')).fetchall()
    t0 = time.perf_counter(); rb = b.execute(CLAIM_TX.format(skip=' SKIP LOCKED')).fetchall(); wait = (time.perf_counter() - t0) * 1000
    c3 = psycopg.connect(URL); rc = c3.execute(CLAIM_TX.format(skip=' SKIP LOCKED')).fetchall()
    c4 = psycopg.connect(URL); rd = c4.execute(CLAIM_TX.format(skip=' SKIP LOCKED')).fetchall()
    out['skip_locked'] = {'a': [r[0] for r in ra], 'b': [r[0] for r in rb], 'c': [r[0] for r in rc], 'd_when_all_locked': [r[0] for r in rd], 'b_wait_under_ms': 200 if wait < 200 else round(wait)}
    for c in (a, b, c3, c4): c.rollback()

    # 3. Claim held only by an open transaction: the worker's backend dies, the row is claimable again at once
    reset(admin, 2)
    ra = a.execute(CLAIM_TX.format(skip=' SKIP LOCKED')).fetchall()
    pid = a.execute('SELECT pg_backend_pid()').fetchone()[0]
    admin.execute('SELECT pg_terminate_backend(%s)', (pid,)); time.sleep(.5)
    rb = b.execute(CLAIM_TX.format(skip=' SKIP LOCKED')).fetchall(); b.rollback()
    out['tx_claim_worker_killed'] = {'a_claimed': [r[0] for r in ra], 'b_after_kill': [r[0] for r in rb]}
    a = psycopg.connect(URL)

    # 4. Lease claim committed, then the worker stops: the job waits for its lease to expire
    reset(admin, 2)
    a.execute("SET application_name = 'w1'")
    r1 = a.execute(CLAIM_LEASE, (2, 'w1')).fetchall(); a.commit()
    r2 = b.execute(CLAIM_LEASE, (2, 'w2')).fetchall(); b.commit()
    r3 = b.execute(CLAIM_LEASE, (2, 'w2')).fetchall(); b.commit()
    time.sleep(2.5)
    r4 = b.execute(CLAIM_LEASE, (2, 'w2')).fetchall(); b.commit()
    # w1 wakes up and tries to finish job 1 without checking ownership, then with a guard
    blind = a.execute("UPDATE jobs SET status = 'done' WHERE id = %s", (r1[0][0],)).rowcount; a.rollback()
    guarded = a.execute("UPDATE jobs SET status = 'done' WHERE id = %s AND worker = %s AND attempts = %s", (r1[0][0], 'w1', r1[0][1])).rowcount; a.rollback()
    out['lease_claim'] = {'w1_first': r1, 'w2_second': r2, 'w2_third_before_expiry': r3, 'w2_after_expiry': r4,
                          'w1_blind_finish_rows': blind, 'w1_guarded_finish_rows': guarded}

    # 5. Order: three workers with different job durations; completion order is not id order
    reset(admin, 9)
    done = []; lock = threading.Lock()
    durations = {1: .6, 2: .1, 3: .1, 4: .1, 5: .3, 6: .1, 7: .1, 8: .1, 9: .1}
    def run(name):
        c = psycopg.connect(URL)
        while True:
            row = c.execute(CLAIM_TX.format(skip=' SKIP LOCKED')).fetchone()
            if not row: c.rollback(); break
            time.sleep(durations[row[0]])
            c.execute("UPDATE jobs SET status = 'done', worker = %s WHERE id = %s", (name, row[0])); c.commit()
            with lock: done.append(row[0])
        c.close()
    ths = [threading.Thread(target=run, args=(f'w{i}',)) for i in range(1, 4)]
    [t.start() for t in ths]; [t.join() for t in ths]
    out['completion_order'] = done

    # 6. Plan for the claim query with the partial index
    reset(admin, 2000)
    admin.execute('ANALYZE jobs')
    out['plan'] = [r[0] for r in admin.execute('EXPLAIN (COSTS OFF) ' + CLAIM_TX.format(skip=' SKIP LOCKED')).fetchall()]
    print(json.dumps(out, indent=1, default=str))


try:
    main()
finally:
    subprocess.run([str(BIN / ('pg_ctl' + EXE)), '-D', str(CLUSTER), '-m', 'fast', '-w', 'stop'], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
