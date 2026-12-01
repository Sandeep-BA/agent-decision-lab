"""Where do PostgreSQL sequence gaps come from, and what does a gapless counter cost?
Author: Sandeep Belgavi.

Usage: PG_DSN='host=127.0.0.1 port=5432 user=postgres dbname=postgres' python probe.py [out.json]
Use a scratch database: the script drops and recreates the tables book_order, invoice and invoice_counter
and the sequence cached_seq. All rows are synthetic Belgavi's Book Store orders.
The crash scenario (restart after an immediate shutdown) is run separately by crash_probe.py because it needs
pg_ctl access to the server.
"""
import json
import os
import sys
import time

import psycopg

SETUP = """
DROP TABLE IF EXISTS book_order, invoice, invoice_counter;
DROP SEQUENCE IF EXISTS cached_seq;
CREATE TABLE book_order (id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, order_ref text UNIQUE NOT NULL, title text NOT NULL);
CREATE SEQUENCE cached_seq CACHE 20;
CREATE TABLE invoice_counter (series text PRIMARY KEY, last_no bigint NOT NULL);
INSERT INTO invoice_counter VALUES ('BB-2026', 0);
CREATE TABLE invoice (series text NOT NULL, no bigint NOT NULL, order_ref text NOT NULL, PRIMARY KEY (series, no));
"""

NEXT_INVOICE = ("UPDATE invoice_counter SET last_no = last_no + 1 WHERE series = 'BB-2026' RETURNING last_no")


def ids(conn):
    return [r[0] for r in conn.execute('SELECT id FROM book_order ORDER BY id')]


def run(dsn):
    out = {}
    with psycopg.connect(dsn, autocommit=True) as a, psycopg.connect(dsn, autocommit=True) as b:
        out['server_version'] = a.execute('SHOW server_version').fetchone()[0]
        a.execute(SETUP)

        # 1. A rolled-back insert still consumed its identity value.
        a.execute("INSERT INTO book_order (order_ref, title) VALUES ('BB-1301', 'Atlas of Rivers')")
        a.execute('BEGIN')
        a.execute("INSERT INTO book_order (order_ref, title) VALUES ('BB-1302', 'Bread at Home')")
        a.execute('ROLLBACK')
        a.execute("INSERT INTO book_order (order_ref, title) VALUES ('BB-1303', 'Clockwork Garden')")
        out['rollback_gap'] = ids(a)

        # 2. ON CONFLICT DO NOTHING evaluates the identity default before it finds the conflict.
        a.execute("INSERT INTO book_order (order_ref, title) VALUES ('BB-1303', 'Clockwork Garden') ON CONFLICT (order_ref) DO NOTHING")
        a.execute("INSERT INTO book_order (order_ref, title) VALUES ('BB-1304', 'Desert Stars')")
        out['on_conflict_gap'] = ids(a)

        # 3. A failed statement (check on a NOT NULL column) also consumes a value.
        try:
            a.execute("INSERT INTO book_order (order_ref, title) VALUES ('BB-1305', NULL)")
        except psycopg.errors.NotNullViolation as e:
            out['failed_insert_error'] = e.sqlstate
        a.execute("INSERT INTO book_order (order_ref, title) VALUES ('BB-1306', 'Every Small Thing')")
        out['failed_insert_gap'] = ids(a)

        # 4. CACHE 20: each session reserves a block, so values interleave across sessions.
        seq = []
        for conn, name in ((a, 'a'), (b, 'b'), (a, 'a'), (b, 'b')):
            seq.append([name, conn.execute("SELECT nextval('cached_seq')").fetchone()[0]])
        out['cache_20_two_sessions'] = seq

        # 5. Commit order differs from id order: A takes an id first but commits last.
        a.execute('BEGIN')
        a.execute("INSERT INTO book_order (order_ref, title) VALUES ('BB-1307', 'Fable of Lamps')")
        b.execute("INSERT INTO book_order (order_ref, title) VALUES ('BB-1308', 'Garden of Maps')")
        visible_before = ids(b)
        a.execute('COMMIT')
        out['commit_order'] = {'visible_while_first_open': visible_before, 'after_first_commits': ids(b)}

        # 6. A gapless counter: the number is taken inside the invoice transaction, so a rollback returns it.
        a.execute('BEGIN')
        n = a.execute(NEXT_INVOICE).fetchone()[0]
        a.execute("INSERT INTO invoice VALUES ('BB-2026', %s, 'BB-1301')", (n,))
        a.execute('COMMIT')
        a.execute('BEGIN')
        n = a.execute(NEXT_INVOICE).fetchone()[0]
        a.execute("INSERT INTO invoice VALUES ('BB-2026', %s, 'BB-1302')", (n,))
        a.execute('ROLLBACK')
        a.execute('BEGIN')
        n = a.execute(NEXT_INVOICE).fetchone()[0]
        a.execute("INSERT INTO invoice VALUES ('BB-2026', %s, 'BB-1303')", (n,))
        a.execute('COMMIT')
        out['gapless_after_rollback'] = [r[0] for r in a.execute('SELECT no FROM invoice ORDER BY no')]

        # 7. The price: a second transaction waits on the counter row until the first ends.
        a.execute('BEGIN')
        a.execute(NEXT_INVOICE)
        b.execute("SET lock_timeout = '300ms'")
        t0 = time.perf_counter()
        try:
            b.execute(NEXT_INVOICE)
            out['second_writer'] = 'not blocked'
        except psycopg.errors.LockNotAvailable as e:
            out['second_writer'] = {'sqlstate': e.sqlstate, 'waited_at_least_ms': 300,
                                    'waited_under_2s': (time.perf_counter() - t0) < 2.0}
        a.execute('ROLLBACK')
        b.execute('RESET lock_timeout')
        out['counter_after_both'] = a.execute("SELECT last_no FROM invoice_counter").fetchone()[0]
    return out


if __name__ == '__main__':
    result = run(os.environ['PG_DSN'])
    text = json.dumps(result, indent=2)
    print(text)
    if len(sys.argv) > 1:
        with open(sys.argv[1], 'w', encoding='utf-8', newline='\n') as f:
            f.write(text + '\n')
