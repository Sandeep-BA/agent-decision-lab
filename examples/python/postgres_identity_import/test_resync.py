"""Tests for the identity resync companion. Author: Sandeep Belgavi."""
import json
import unittest
from pathlib import Path

import resync

HERE = Path(__file__).resolve().parent


class ResyncTest(unittest.TestCase):
    def test_sql_uses_three_argument_setval(self):
        sql = resync.resync_sql('book_order')
        self.assertIn("COALESCE((SELECT max(id) FROM public.book_order), 0) + 1, false", sql)

    def test_unsafe_identifiers_are_refused(self):
        for bad in ('Book', 'a;drop', '1x', 'x' * 64):
            with self.assertRaises(ValueError):
                resync.resync_sql(bad)

    def test_measured_failures_before_the_fix(self):
        m = json.loads((HERE / 'measured_pg.json').read_text(encoding='utf-8'))['article6']
        self.assertTrue(m['by default: next app insert'].startswith('ERROR 23505'))
        self.assertTrue(m['always: insert explicit id'].startswith('ERROR 428C9'))
        self.assertTrue(m['always: next app insert'].startswith('ERROR 23505'))
        self.assertEqual(m['by default: insert after setval'], [[6]])
        self.assertEqual(m['always: insert after restart'], [[6]])

    def test_two_argument_setval_with_null_max_does_nothing(self):
        m = json.loads((HERE / 'measured_pg.json').read_text(encoding='utf-8'))['article6']
        self.assertEqual(m['setval on empty table with max=null'], [[None]])
        self.assertEqual(m['empty: next insert'], [[1]])

    def test_each_failed_insert_still_consumes_a_value(self):
        m = json.loads((HERE / 'measured_pg.json').read_text(encoding='utf-8'))['article6']
        tries = m['repeated app inserts after import of 1..3']
        self.assertEqual(sum(1 for t in tries if isinstance(t, str) and t.startswith('ERROR 23505')), 3)
        self.assertEqual(tries[3], [[4]])

    def test_measured_resync_run(self):
        text = (HERE / 'measured_resync.txt').read_text(encoding='utf-8')
        self.assertIn('after [(8, False, 7)]', text)
        self.assertIn('next id [(8,)]', text)
        self.assertIn('empty table, next id [(1,)]', text)


if __name__ == '__main__':
    unittest.main()
