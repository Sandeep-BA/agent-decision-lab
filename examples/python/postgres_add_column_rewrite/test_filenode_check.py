"""Tests: statement splitting offline; with PGURL set, the rewrite detection against a scratch database.

Author: Sandeep Belgavi. The live test creates a 200,000-row table inside a transaction that is rolled back.
"""
import os
import re
import unittest
from pathlib import Path

from filenode_check import check, statements

HERE = Path(__file__).parent


class OfflineTest(unittest.TestCase):
    def test_split(self):
        s = statements((HERE / 'sample_migration.sql').read_text(encoding='utf-8'))
        self.assertEqual(len(s), 4)
        self.assertIn('rewrite-ok', s[3])

    def test_recorded_probe_rewrites(self):
        rows = [l for l in (HERE / 'recorded_addcol_probe.txt').read_text(encoding='utf-8').splitlines() if 'rewrite=' in l]
        rewrites = sorted(re.split(r'\s+rewrite=', l)[0].strip() for l in rows if 'rewrite=True' in l)
        self.assertEqual(rewrites, sorted(['add column default clock_timestamp()', 'add column default gen_random_uuid()',
                                           'add column default random()', 'add column generated stored', 'alter type int -> bigint']))
        self.assertEqual(len(rows), 12)


@unittest.skipUnless(os.environ.get('PGURL'), 'set PGURL to a scratch PostgreSQL 18 database')
class LiveTest(unittest.TestCase):
    def test_detects_rewrites_and_rolls_back(self):
        import psycopg
        with psycopg.connect(os.environ['PGURL']) as conn:
            conn.execute('create temp table if not exists _probe_marker (x int)')
            with conn.transaction(force_rollback=True):
                conn.execute('create table orders (id int primary key, qty int)')
                conn.execute('insert into orders select g, g % 7 from generate_series(1, 200000) g')
                rep, bad = check(conn, statements((HERE / 'sample_migration.sql').read_text(encoding='utf-8')), max_mb=1)
            self.assertEqual([r['rewritten'] for r in rep], [[], [], ['orders'], ['orders']])
            self.assertEqual([r['ok'] for r in rep], [True, True, False, True])
            self.assertTrue(bad)
            self.assertIsNone(conn.execute("select to_regclass('orders')").fetchone()[0])


if __name__ == '__main__':
    unittest.main()
