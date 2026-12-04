"""Expected-outcome checks. Author: Sandeep Belgavi.

Offline: the recorded PostgreSQL 18.4 run must show the documented mechanism.
Live: set PG_BIN (directory with initdb, pg_ctl and postgres) to rebuild a disposable cluster.
"""
import json
import os
import pathlib
import unittest

import demo

RECORDED = json.loads((pathlib.Path(__file__).with_name('recorded-output.json')).read_text(encoding='utf-8'))


class Recorded(unittest.TestCase):
    def test_recorded_mechanism(self):
        self.assertEqual(RECORDED['server_version'], '18.4')
        self.assertEqual(RECORDED['result_artifact_id'], 10000)
        # Before: the ordered created_at scan discards every newer non-matching row first.
        self.assertEqual(RECORDED['before']['index'], 'artifact_probe_created')
        self.assertEqual(RECORDED['before']['rows_removed_by_filter'], 90000)
        # After: the (state, created_at) index reaches the answer directly.
        self.assertEqual(RECORDED['after']['index'], 'artifact_probe_state_created')
        self.assertEqual(RECORDED['after']['rows_removed_by_filter'], 0)

    def test_scan_node_finds_table_access_below_limit(self):
        plan = {'Node Type': 'Limit', 'Plans': [{'Node Type': 'Index Scan', 'Relation Name': 'artifact_probe',
                                                 'Index Name': 'x', 'Actual Rows': 1, 'Rows Removed by Filter': 7}]}
        self.assertEqual(demo.summarize(plan)['rows_removed_by_filter'], 7)


@unittest.skipUnless(os.environ.get('PG_BIN'), 'set PG_BIN to run the live PostgreSQL check')
class Live(unittest.TestCase):
    def test_documented_outcomes(self):
        out = demo.run()
        self.assertIs(out['tested'], True)
        self.assertEqual(out['result_artifact_id'], 10000)
        self.assertEqual(out['after']['rows_removed_by_filter'], 0)


if __name__ == '__main__':
    unittest.main()
