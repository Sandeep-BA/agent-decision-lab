"""Tests for sniff.py against duckdb 2.0.1. Author: Sandeep Belgavi. Run: python -m unittest -v"""
import tempfile
import unittest
from pathlib import Path

from sniff import ignore_errors_by_columns, load, load_into_table, rejects_by_query, write_export


class Sniffer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        d = cls.tmp.name
        cls.late = write_export(d, 'late.csv', 50_000, 'B-1007')
        cls.early = write_export(d, 'early.csv', 1_000, 'B-1007')
        cls.zeros = write_export(d, 'zeros.csv', 30_000, '0070031')

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_late_text_fails_the_load(self):
        r = load(self.late)
        self.assertEqual(r['error'], 'ConversionException')

    def test_early_text_is_sampled(self):
        self.assertEqual(load(self.early)['type'], 'VARCHAR')

    def test_declared_type_or_full_sample_keeps_the_value(self):
        for opts in ({'sample_size': -1}, {'types': "{'store_ref': 'VARCHAR'}"}):
            r = load(self.late, **opts)
            self.assertEqual((r['type'], r['rows_30000_50000'][-1]), ('VARCHAR', 'B-1007'))

    def test_leading_zeros_are_lost_without_an_error(self):
        self.assertEqual(load(self.zeros)['rows_30000_50000'][0], 70031)
        self.assertEqual(load(self.zeros, types="{'store_ref': 'VARCHAR'}")['rows_30000_50000'][0], '0070031')

    def test_ignore_errors_depends_on_the_columns_read(self):
        r = ignore_errors_by_columns(self.late)
        self.assertEqual((r['count(*)'], r['count(store_ref)']), (50_000, 49_999))
        self.assertEqual((r['order 50000, reading order_id'], r['order 50000, reading order_id and store_ref']), (1, 0))

    def test_store_rejects_records_the_skipped_row(self):
        r = rejects_by_query(self.late)
        self.assertEqual(r['count(*)'], {'rows': 50_000, 'rejects': []})
        self.assertEqual(r['count(store_ref)'], {'rows': 49_999, 'rejects': [(50_001, 'store_ref', 'CAST')]})

    def test_table_load_with_declared_columns_rejects_nothing(self):
        self.assertEqual(load_into_table(self.late, False), {'rows': 49_999, 'rejected': 1})
        self.assertEqual(load_into_table(self.late, True), {'rows': 50_000, 'rejected': 0})


if __name__ == '__main__':
    unittest.main()
