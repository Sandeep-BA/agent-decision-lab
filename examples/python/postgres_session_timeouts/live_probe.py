"""Measure what each PostgreSQL session timeout ends and what psycopg reports. Author: Sandeep Belgavi.

Creates a throwaway cluster with initdb in a temporary directory (trust auth on 127.0.0.1, no
password), runs eight checks and prints JSON. Needs PG_BIN pointing at PostgreSQL 17+ binaries.
usage: PG_BIN=/path/to/pg/bin python live_probe.py > recorded.json
"""
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

import psycopg

BIN = Path(os.environ['PG_BIN'])
PORT = int(os.environ.get('PG_PORT', '55431'))


def dsn(user='probe'):
    return f'host=127.0.0.1 port={PORT} user={user} dbname=postgres'


def conn(user='probe', **settings):
    c = psycopg.connect(dsn(user), autocommit=True)
    for k, v in settings.items():
        c.execute(f"SET {k} = '{v}'")
    return c


def err(e):
    first = str(e).strip().splitlines()[0]
    return {'error': type(e).__name__, 'sqlstate': getattr(e, 'sqlstate', None), 'message': first[:80]}


def state(c):
    return {'closed': c.closed, 'broken': c.broken, 'tx': c.info.transaction_status.name}


def checks(out):
    setup = conn()
    out['server'] = setup.execute('show server_version').fetchone()[0]
    setup.execute('create table book_stock(isbn text primary key, qty int)')
    setup.execute("insert into book_stock values ('978-0-00-000001-1', 5)")

    c = conn(statement_timeout='500ms'); t = time.monotonic()
    try: c.execute('select pg_sleep(2)')
    except Exception as e: r = err(e); r['after_s'] = round(time.monotonic() - t, 1)
    r.update(state(c)); r['next_query_ok'] = c.execute('select 1').fetchone()[0] == 1
    out['1_statement_timeout_autocommit'] = r

    c = conn(statement_timeout='500ms'); c.execute('begin'); c.execute('update book_stock set qty = qty - 1')
    try: c.execute('select pg_sleep(2)')
    except Exception as e: r = err(e)
    r.update(state(c))
    try: c.execute('select 1')
    except Exception as e: r['next_statement'] = err(e)
    c.execute('rollback'); r['after_rollback'] = state(c)
    out['2_statement_timeout_in_transaction'] = r

    c = conn(idle_in_transaction_session_timeout='1s'); c.execute('begin'); c.execute('update book_stock set qty = qty - 1')
    other = conn(lock_timeout='5s'); waited = {}

    def writer():
        t0 = time.monotonic(); other.execute('update book_stock set qty = qty + 10'); waited['s'] = time.monotonic() - t0
    th = threading.Thread(target=writer); th.start(); time.sleep(2.0)
    try: c.execute('commit'); r = {'error': None}
    except Exception as e: r = err(e)
    th.join(); r.update(state(c))
    r['blocked_writer_waited_under_1_5s'] = waited['s'] < 1.5
    r['qty_after'] = setup.execute('select qty from book_stock').fetchone()[0]
    out['3_idle_in_transaction_session_timeout'] = r

    c = conn(transaction_timeout='1s'); c.execute('begin'); n = 0; t = time.monotonic()
    try:
        while True:
            c.execute('select pg_sleep(0.3)'); n += 1
    except Exception as e: r = err(e); r['statements_completed'] = n; r['after_s'] = round(time.monotonic() - t, 1)
    r.update(state(c)); out['4_transaction_timeout_many_short_statements'] = r

    c = conn(transaction_timeout='1s'); t = time.monotonic()
    try: c.execute('select pg_sleep(3)')
    except Exception as e: r = err(e); r['after_s'] = round(time.monotonic() - t, 1)
    r.update(state(c)); out['5_transaction_timeout_one_autocommit_statement'] = r

    c = conn(statement_timeout='2s', transaction_timeout='1s'); t = time.monotonic()
    try: c.execute('select pg_sleep(3)')
    except Exception as e: r = err(e); r['after_s'] = round(time.monotonic() - t, 1)
    r.update(state(c)); out['6_both_set_shorter_fires'] = r

    c = conn(idle_session_timeout='1s'); time.sleep(1.6)
    try: c.execute('select 1'); r = {'error': None}
    except Exception as e: r = err(e)
    r.update(state(c)); out['7_idle_session_timeout'] = r

    setup.execute('create role agent_ro login')
    setup.execute("alter role agent_ro set transaction_timeout = '1500ms'")
    a = conn(user='agent_ro')
    r = {'new_session_sees': a.execute('show transaction_timeout').fetchone()[0]}
    a.execute("set transaction_timeout = '10min'")
    r['after_session_set'] = a.execute('show transaction_timeout').fetchone()[0]
    out['8_role_default_can_be_raised_by_the_session'] = r


def main():
    out = {}
    with tempfile.TemporaryDirectory() as tmp:
        data = Path(tmp) / 'data'
        subprocess.run([BIN / 'initdb', '-D', data, '-U', 'probe', '--auth=trust', '-E', 'UTF8'], check=True, capture_output=True)
        subprocess.run([BIN / 'pg_ctl', '-D', data, '-o', f'-p {PORT} -c listen_addresses=127.0.0.1', '-l', Path(tmp) / 'pg.log', '-w', 'start'],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
        try:
            checks(out)
        finally:
            subprocess.run([BIN / 'pg_ctl', '-D', data, '-m', 'fast', 'stop'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
            log = (Path(tmp) / 'pg.log').read_text(encoding='utf-8', errors='replace')
            out['server_log_fatal_lines'] = sorted({l.split('FATAL:', 1)[1].strip() for l in log.splitlines() if 'FATAL:' in l})
    out['psycopg'] = psycopg.__version__
    return out


if __name__ == '__main__':
    json.dump(main(), sys.stdout, indent=2)
    print()
