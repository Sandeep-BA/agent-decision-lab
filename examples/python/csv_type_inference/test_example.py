"""Tests for the CSV load contract. Author: Sandeep Belgavi. The scan tests use the standard library only;
the pandas tests run only when pandas is installed (requirements-probe.txt pins 3.1.1)."""
import io
import json
import unittest
from pathlib import Path

import contract as c

HERE = Path(__file__).resolve().parent
try:
    import pandas as pd
except ImportError:  # pragma: no cover
    pd = None


class Scan(unittest.TestCase):
    def test_flags_each_risk(self):
        r = c.scan(c.SAMPLE)
        self.assertIn('leading zeros', r['isbn']['risks'][0])
        self.assertIn('NA, null', r['region']['risks'][0])
        self.assertIn('2**53', r['parent_order_id']['risks'][0])
        self.assertEqual(r['order_id']['risks'], [])

    def test_contract_reads_strings_for_risky_columns(self):
        k = c.contract(c.scan(c.SAMPLE))
        self.assertEqual(k['dtype']['customer_code'], 'string')
        self.assertEqual(k['dtype']['qty'], 'Int64')
        self.assertFalse(k['keep_default_na'])
        self.assertEqual(k['na_values'], {'qty': [''], 'parent_order_id': ['']})

    def test_recorded_defaults(self):
        rec = (HERE / 'recorded-pandas-3.1.1.txt').read_text(encoding='utf-8')
        self.assertIn('"pandas": "3.1.1"', rec)
        self.assertIn('9007199254740992.0', rec)

    def test_example_output_is_pinned(self):
        self.assertEqual(c.build(), json.loads((HERE / 'expected.json').read_text(encoding='utf-8')))


@unittest.skipIf(pd is None, 'pandas not installed')
class WithPandas(unittest.TestCase):
    def test_default_na_list_matches_this_pandas(self):
        from pandas._libs.parsers import STR_NA_VALUES
        self.assertEqual(set(STR_NA_VALUES), c.DEFAULT_NA)

    def test_contract_round_trips_the_file(self):
        df = pd.read_csv(io.StringIO(c.SAMPLE), **c.contract(c.scan(c.SAMPLE)))
        self.assertEqual(list(df['customer_code']), ['00412', '00977', '01200'])
        self.assertEqual(list(df['region']), ['NA', 'EU', 'null'])
        self.assertEqual(df['parent_order_id'][0], '9007199254740993')
        self.assertTrue(pd.isna(df['qty'][1]))

    def test_defaults_change_the_data(self):
        df = pd.read_csv(io.StringIO(c.SAMPLE))
        self.assertEqual(int(df['customer_code'][0]), 412)
        self.assertTrue(pd.isna(df['region'][0]))
        self.assertEqual(int(df['parent_order_id'][0]), 9007199254740992)


if __name__ == '__main__':
    unittest.main()
