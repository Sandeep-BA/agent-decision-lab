"""Sequence values after crash recovery. Author: Sandeep Belgavi.

Usage: PG_BIN=/path/to/pg/bin PGDATA=/path/to/scratch/cluster PG_PORT=5432 python crash_probe.py [out.json]
Only for a disposable cluster you started yourself: it stops the server with an immediate shutdown (no checkpoint,
the same recovery path as a crash) and starts it again. Each case takes a few values, crashes, and takes one more.
"""
import json
import os
import subprocess
import sys
import time

import psycopg

BIN, DATA, PORT = os.environ['PG_BIN'], os.environ['PGDATA'], os.environ.get('PG_PORT', '5432')
DSN = f'host=127.0.0.1 port={PORT} user=postgres dbname=postgres'


def pg_ctl(*args):
    # Never capture pg_ctl pipes: the postmaster inherits them and the call would hang.
    subprocess.run([os.path.join(BIN, 'pg_ctl'), '-D', DATA, *args], stdin=subprocess.DEVNULL,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)


def connect():
    for _ in range(60):
        try:
            return psycopg.connect(DSN, autocommit=True)
        except psycopg.OperationalError:
            time.sleep(0.5)
    raise SystemExit('server did not come back')


def case(name, cache, taken):
    with connect() as c:
        c.execute(f'DROP SEQUENCE IF EXISTS {name}')
        c.execute(f'CREATE SEQUENCE {name} CACHE {cache}')
        c.execute('CHECKPOINT')
        before = [c.execute(f"SELECT nextval('{name}')").fetchone()[0] for _ in range(taken)]
    pg_ctl('stop', '-m', 'immediate', '-w')
    pg_ctl('start', '-w', '-o', f'-p {PORT} -c listen_addresses=127.0.0.1', '-l', os.path.join(DATA, 'probe-restart.log'))
    with connect() as c:
        after = c.execute(f"SELECT nextval('{name}')").fetchone()[0]
    return {'cache': cache, 'values_before_crash': before, 'first_value_after_recovery': after,
            'skipped': after - before[-1] - 1}


if __name__ == '__main__':
    out = {'cases': [case('crash_seq_a', 1, 1), case('crash_seq_b', 1, 5), case('crash_seq_c', 1, 40), case('crash_seq_d', 20, 1)]}
    with connect() as c:
        out['server_version'] = c.execute('SHOW server_version').fetchone()[0]
    text = json.dumps(out, indent=2)
    print(text)
    if len(sys.argv) > 1:
        with open(sys.argv[1], 'w', encoding='utf-8', newline='\n') as f:
            f.write(text + '\n')
