"""Tests for truthful compaction. Author: Sandeep Belgavi."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

import history

HERE = Path(__file__).resolve().parent
ROWS = {r['strategy']: r for r in history.run()}


class CompactionTests(unittest.TestCase):
    def test_rewrite_claims_values_the_store_does_not_hold(self):
        self.assertEqual(ROWS['rewrite']['claims_contradicted_by_store'], ['978-0-00-000001-1', '978-0-00-000003-5'])
        self.assertEqual(ROWS['rewrite']['open_work_stated'], [])

    def test_drop_hides_the_wrong_price_and_keeps_the_false_receipt(self):
        self.assertEqual(ROWS['drop']['claims_contradicted_by_store'], ['978-0-00-000003-5'])
        self.assertEqual(ROWS['drop']['open_work_stated'], [])

    def test_unedited_history_still_trusts_the_lost_write(self):
        self.assertEqual(ROWS['keep']['claims_contradicted_by_store'], ['978-0-00-000003-5'])

    def test_truthful_record_matches_the_store_and_states_open_work(self):
        r = ROWS['truthful']
        self.assertEqual(r['claims_contradicted_by_store'], [])
        self.assertEqual(r['open_work_stated'], r['open_work_in_store'])

    def test_example_prints_expected(self):
        out = subprocess.run([sys.executable, 'example.py'], cwd=HERE, capture_output=True, text=True, check=True).stdout
        self.assertEqual(json.loads(out), json.loads((HERE / 'expected.json').read_text(encoding='utf-8')))


if __name__ == '__main__':
    unittest.main()
