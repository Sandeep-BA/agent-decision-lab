"""Tests for actor attribution. Author: Sandeep Belgavi. The model tests use the standard library only;
the PostgreSQL test runs only when PG_DSN points at a scratch database and psycopg is installed."""
import json
import os
import re
import subprocess
import sys
import unittest
from pathlib import Path

import pool_model as m

HERE = Path(__file__).resolve().parent


class PooledSessionModel(unittest.TestCase):
    def test_transaction_local_fails_closed_for_the_next_request(self):
        out = m.requests('local')
        self.assertEqual(out[0]['on_behalf_of'], 'geetha')
        self.assertEqual([o.get('error') for o in out[1:]], ['changed without an actor'] * 2)

    def test_session_level_set_misattributes_later_requests(self):
        out = m.requests('session')
        self.assertEqual([o['on_behalf_of'] for o in out], ['geetha'] * 3)

    def test_pool_reset_stops_the_leak(self):
        self.assertEqual(m.requests_with_pool_reset()[1].get('error'), 'changed without an actor')

    def test_set_local_outside_a_transaction_is_refused(self):
        with self.assertRaises(RuntimeError):
            m.Session().set_local(actor_type='agent')

    def test_sql_uses_transaction_local_settings_in_the_good_path(self):
        sql = (HERE / 'audit.sql').read_text(encoding='utf-8')
        self.assertIn("current_setting('app.actor_type', true)", sql)
        self.assertRegex(sql, r"set_config\('app\.actor_type', 'agent', true\)")

    def test_recording_matches_the_model(self):
        rec = (HERE / 'recorded-postgresql-18.4.txt').read_text(encoding='utf-8')
        self.assertEqual(rec.count('changed without an actor'), 2)
        self.assertEqual(rec.count('needs on_behalf_of and run_id'), 1)
        self.assertIn("(3, 'proposed', 'rejected', 'postgres', 'agent', 'refund-agent', 'geetha', 'run-7f3a', None)", rec)

    def test_example_output_is_pinned(self):
        self.assertEqual(m.build(), json.loads((HERE / 'expected.json').read_text(encoding='utf-8')))


@unittest.skipUnless(os.environ.get('PG_DSN'), 'set PG_DSN to a scratch PostgreSQL database to run the live probe')
class LivePostgres(unittest.TestCase):
    def test_live_probe_matches_recording(self):
        out = subprocess.run([sys.executable, 'run_probe.py', 'audit.sql'], cwd=HERE, capture_output=True, text=True, check=True).stdout
        self.assertEqual(out.count('changed without an actor'), 2)
        self.assertIn("'geetha', 'run-7f3a', None), (3, 'proposed', 'rejected'", out)


if __name__ == '__main__':
    unittest.main()
