"""SQLite lock upgrades: a deterministic model and a real two-connection run. Author: Sandeep Belgavi.

A timeline is a list of (ms, connection, statement). Statements: BEGIN, BEGIN IMMEDIATE,
SELECT, UPDATE, COMMIT, ROLLBACK. Every UPDATE subtracts one copy from a single stock row
that starts at 5. `model()` predicts each statement's result from the locking rules;
`real()` runs the same timeline against SQLite with one thread per connection.

Rules the model encodes (SQLite documentation, measured on CPython 3.13 / SQLite 3.49):
- A connection that already holds a read transaction and asks for the write lock gets
  SQLITE_BUSY at once: the busy handler is not invoked, whatever busy_timeout says.
- In WAL mode, a read transaction whose snapshot is older than the latest commit cannot
  write: SQLITE_BUSY_SNAPSHOT, also at once.
- A connection with no open transaction (BEGIN IMMEDIATE, or an autocommit UPDATE) waits
  up to busy_timeout for the write lock.
- Rollback-journal COMMIT needs every other reader gone and waits up to busy_timeout.
"""
import json, os, sqlite3, sys, tempfile, threading, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
STMTS = {'BEGIN', 'BEGIN IMMEDIATE', 'SELECT', 'UPDATE', 'COMMIT', 'ROLLBACK'}


def parse(text):
    out = []
    for n, line in enumerate(l.strip() for l in text.strip().splitlines()):
        if not line or line.startswith('#'):
            continue
        parts = line.split(None, 2)
        if len(parts) != 3 or parts[1] not in ('A', 'B') or parts[2].upper() not in STMTS:
            raise ValueError(f'line {n + 1}: expected "<ms> <A|B> <statement>", got {line!r}')
        ms = int(parts[0])
        if ms < 0 or ms > 60000:
            raise ValueError(f'line {n + 1}: time must be 0..60000 ms')
        out.append((ms, parts[1], parts[2].upper()))
    if not out:
        raise ValueError('timeline is empty')
    return out


def model(journal, busy_ms, timeline):
    """Deterministic 1 ms tick model. Within one tick A acts before B."""
    if journal not in ('rollback', 'wal'):
        raise ValueError('journal must be rollback or wal')
    if not 0 <= busy_ms <= 30000:
        raise ValueError('busy_timeout must be 0..30000 ms')
    queues = {c: [(ms, s) for ms, cc, s in timeline if cc == c] for c in 'AB'}
    st = {c: {'tx': None, 'read': False, 'write': False, 'snap': None, 'pending': False,
              'dirty': 0, 'wait_since': None} for c in 'AB'}
    commits, qty, rows = 0, 5, []
    nxt = {'A': 0, 'B': 0}
    ready = {'A': 0, 'B': 0}
    other = {'A': 'B', 'B': 'A'}
    horizon = max(ms for ms, _, _ in timeline) + busy_ms + 2

    def writer_elsewhere(c):
        o = st[other[c]]
        return o['write'] or o['pending']

    def done(c, now, stmt, result, waited):
        rows.append({'ms': now, 'conn': c, 'stmt': stmt, 'result': result, 'waited_ms': waited})
        st[c]['wait_since'] = None
        nxt[c] += 1
        ready[c] = now

    def try_wait(c, now, stmt, can_wait):
        s = st[c]
        if not can_wait:
            done(c, now, stmt, 'SQLITE_BUSY', 0)
            return
        if s['wait_since'] is None:
            s['wait_since'] = now
        if now - s['wait_since'] >= busy_ms:
            done(c, now, stmt, 'SQLITE_BUSY', now - s['wait_since'])

    def end_tx(c):
        s = st[c]
        s.update(tx=None, read=False, write=False, snap=None, pending=False, dirty=0)

    for now in range(horizon + 1):
        for c in 'AB':
            q, s = queues[c], st[c]
            if nxt[c] >= len(q):
                continue
            ms, stmt = q[nxt[c]]
            if now < max(ms, ready[c]):
                continue
            waited = 0 if s['wait_since'] is None else now - s['wait_since']
            if stmt in ('BEGIN', 'BEGIN IMMEDIATE'):
                if s['tx']:
                    done(c, now, stmt, 'ERROR: transaction already open', 0)
                    continue
                if stmt == 'BEGIN':
                    s['tx'] = 'deferred'
                    done(c, now, stmt, 'OK', 0)
                elif writer_elsewhere(c):
                    try_wait(c, now, stmt, True)
                else:
                    s.update(tx='immediate', write=True, snap=commits)
                    done(c, now, stmt, 'OK', waited)
            elif stmt == 'SELECT':
                if journal == 'rollback' and st[other[c]]['pending'] and not s['read'] and not s['write']:
                    try_wait(c, now, stmt, True)  # a new SHARED lock waits behind a PENDING writer
                    continue
                if s['tx'] and s['snap'] is None:
                    s['snap'] = commits
                if s['tx']:
                    s['read'] = True
                done(c, now, stmt, f'OK qty={qty - s["dirty"] if s["write"] else qty}', waited)
            elif stmt == 'UPDATE':
                in_read_tx = bool(s['tx']) and (s['read'] or s['snap'] is not None)
                if not s['write']:
                    if writer_elsewhere(c):
                        try_wait(c, now, stmt, not in_read_tx)
                        continue
                    if journal == 'wal' and s['snap'] is not None and s['snap'] != commits:
                        done(c, now, stmt, 'SQLITE_BUSY_SNAPSHOT', 0)
                        continue
                    s['write'] = True
                    if s['snap'] is None:
                        s['snap'] = commits
                if s['tx']:
                    s['dirty'] += 1
                    done(c, now, stmt, 'OK', waited)
                else:  # autocommit statement
                    if journal == 'rollback' and st[other[c]]['read']:
                        s['pending'] = True
                        try_wait(c, now, stmt, True)
                        if s['wait_since'] is None:  # gave up
                            s.update(write=False, pending=False, snap=None)
                        continue
                    qty -= 1
                    commits += 1
                    s.update(write=False, pending=False, snap=None)
                    done(c, now, stmt, 'OK', waited)
            elif stmt in ('COMMIT', 'ROLLBACK'):
                if not s['tx']:
                    done(c, now, stmt, 'ERROR: no transaction', 0)
                    continue
                if stmt == 'COMMIT' and s['dirty'] and journal == 'rollback' and st[other[c]]['read']:
                    s['pending'] = True
                    try_wait(c, now, stmt, True)
                    if s['wait_since'] is None:
                        s['pending'] = False  # still RESERVED; transaction stays open
                    continue
                if stmt == 'COMMIT' and s['dirty']:
                    qty -= s['dirty']
                    commits += 1
                end_tx(c)
                done(c, now, stmt, 'OK', waited)
    for c in 'AB':
        for ms, stmt in queues[c][nxt[c]:]:
            rows.append({'ms': None, 'conn': c, 'stmt': stmt, 'result': 'not reached', 'waited_ms': 0})
    rows.sort(key=lambda r: (r['ms'] if r['ms'] is not None else 10 ** 9, r['conn']))
    busy = [r for r in rows if r['result'].startswith('SQLITE_BUSY')]
    return {'rows': rows, 'final_qty': qty,
            'metrics': {'busy_errors': len(busy), 'busy_without_wait': sum(1 for r in busy if r['waited_ms'] == 0),
                        'total_wait_ms': sum(r['waited_ms'] for r in rows), 'final_qty': qty}}


def real(journal, busy_ms, timeline):
    """Run the timeline against SQLite. Times are wall-clock offsets; results only, no timings asserted."""
    d = tempfile.mkdtemp()
    path = os.path.join(d, 'shop.db')
    c = sqlite3.connect(path, isolation_level=None)
    c.execute('PRAGMA journal_mode=' + ('wal' if journal == 'wal' else 'delete'))
    c.execute('CREATE TABLE stock(isbn TEXT PRIMARY KEY, qty INTEGER)')
    c.execute("INSERT INTO stock VALUES ('978-1', 5)")
    c.close()
    sql = {'BEGIN': 'BEGIN', 'BEGIN IMMEDIATE': 'BEGIN IMMEDIATE', 'SELECT': 'SELECT qty FROM stock',
           'UPDATE': 'UPDATE stock SET qty = qty - 1', 'COMMIT': 'COMMIT', 'ROLLBACK': 'ROLLBACK'}
    rows, lock, t0 = [], threading.Lock(), time.perf_counter() + 0.05

    def worker(conn_name):
        db = sqlite3.connect(path, isolation_level=None, timeout=busy_ms / 1000, check_same_thread=False)
        for ms, cc, stmt in timeline:
            if cc != conn_name:
                continue
            delay = t0 + ms / 1000 - time.perf_counter()
            if delay > 0:
                time.sleep(delay)
            start = time.perf_counter()
            try:
                cur = db.execute(sql[stmt]).fetchall()
                result = f'OK qty={cur[0][0]}' if stmt == 'SELECT' else 'OK'
            except sqlite3.OperationalError as e:
                result = getattr(e, 'sqlite_errorname', None) or str(e)
                if result not in ('SQLITE_BUSY', 'SQLITE_BUSY_SNAPSHOT'):
                    result = 'ERROR: ' + str(e)
            with lock:
                rows.append({'conn': conn_name, 'stmt': stmt, 'result': result,
                             'waited_ms': round((time.perf_counter() - start) * 1000)})
        if db.in_transaction:
            db.rollback()
        db.close()

    threads = [threading.Thread(target=worker, args=(n,)) for n in 'AB']
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    qty = sqlite3.connect(path).execute('SELECT qty FROM stock').fetchone()[0]
    return {'rows': rows, 'final_qty': qty, 'sqlite': sqlite3.sqlite_version}


def outcome(rows):
    """Order-independent summary: per connection, the list of (statement, result) in order."""
    return {c: [(r['stmt'], r['result']) for r in rows if r['conn'] == c] for c in 'AB'}


def load():
    return json.loads((HERE / 'fixtures.json').read_text(encoding='utf-8'))


if __name__ == '__main__':
    fx = load()
    run_real = '--real' in sys.argv
    for name, f in fx.items():
        m = model(f['journal'], f['busy_ms'], parse(f['timeline']))
        print(f'== {name}: {f["journal"]}, busy_timeout {f["busy_ms"]} ms -> final qty {m["final_qty"]}, '
              f'{m["metrics"]["busy_errors"]} busy ({m["metrics"]["busy_without_wait"]} without waiting)')
        for r in m['rows']:
            print(f'   {str(r["ms"]):>5} ms  {r["conn"]}  {r["stmt"]:<16} {r["result"]}'
                  + (f'  (waited {r["waited_ms"]} ms)' if r['waited_ms'] else ''))
        if run_real:
            rr = real(f['journal'], f['busy_ms'], parse(f['timeline']))
            same = outcome(m['rows']) == outcome(rr['rows']) and m['final_qty'] == rr['final_qty']
            print(f'   real SQLite {rr["sqlite"]}: final qty {rr["final_qty"]}, outcomes match model: {same}')
