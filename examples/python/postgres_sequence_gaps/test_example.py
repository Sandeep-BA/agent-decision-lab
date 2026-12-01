"""Checks for the sequence-gap probes. Author: Sandeep Belgavi.

The recorded tests read recorded-*.json (PostgreSQL 18.4) and need only the standard library.
With PG_DSN set to a scratch database, test_live reruns probe.py and requires the same results.
"""
import json
import os
import unittest


def load(name):
    with open(name, encoding='utf-8') as f:
        return json.load(f)


class Recorded(unittest.TestCase):
    def setUp(self):
        self.r = load('recorded-postgresql-18.4.json')
        self.c = load('recorded-crash-postgresql-18.4.json')

    def test_rollback_and_failed_statements_leave_gaps(self):
        self.assertEqual(self.r['rollback_gap'], [1, 3])
        self.assertEqual(self.r['on_conflict_gap'], [1, 3, 5])
        self.assertEqual((self.r['failed_insert_error'], self.r['failed_insert_gap']), ('23502', [1, 3, 5, 7]))

    def test_cache_hands_blocks_to_sessions(self):
        self.assertEqual(self.r['cache_20_two_sessions'], [['a', 1], ['b', 21], ['a', 2], ['b', 22]])

    def test_commit_order_is_not_id_order(self):
        self.assertEqual(self.r['commit_order'], {'visible_while_first_open': [1, 3, 5, 7, 9], 'after_first_commits': [1, 3, 5, 7, 8, 9]})

    def test_gapless_counter(self):
        self.assertEqual(self.r['gapless_after_rollback'], [1, 2])
        self.assertEqual(self.r['second_writer']['sqlstate'], '55P03')
        self.assertEqual(self.r['counter_after_both'], 2)

    def test_crash_recovery_skips_prelogged_values(self):
        got = [(x['values_before_crash'][-1], x['first_value_after_recovery']) for x in self.c['cases']]
        self.assertEqual(got, [(1, 34), (5, 34), (40, 67), (1, 53)])


@unittest.skipUnless(os.environ.get('PG_DSN'), 'set PG_DSN to a scratch database to run the live probe')
class Live(unittest.TestCase):
    def test_live(self):
        import probe
        self.assertEqual(json.loads(json.dumps(probe.run(os.environ['PG_DSN']))), load('recorded-postgresql-18.4.json'))


if __name__ == '__main__':
    unittest.main()
