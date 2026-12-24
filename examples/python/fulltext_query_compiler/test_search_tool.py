"""Tests for search_tool.py. Author: Sandeep Belgavi. Run: python -m unittest -v"""
import sqlite3
import unittest

from search_tool import QueryRejected, compile_fts5, open_db, search, search_raw


class RawMatchIsSyntax(unittest.TestCase):
    def setUp(self):
        self.db = open_db()

    def test_operators_in_agent_text_change_the_result(self):
        self.assertEqual(search_raw(self.db, 'refund OR gift'), ['CASE-4101', 'CASE-4102', 'CASE-4103', 'CASE-4105'])
        self.assertEqual(search_raw(self.db, 'refund NOT damaged'), ['CASE-4102', 'CASE-4105'])

    def test_ordinary_text_raises_syntax_errors(self):
        for q in ["don't refund", 'refund "policy', 'C++ primer', 'refund -damaged']:
            self.assertTrue(str(search_raw(self.db, q)).startswith('error:'), q)

    def test_raw_text_reaches_a_column_the_agent_should_not_search(self):
        self.assertEqual(search_raw(self.db, 'chargeback'), ['CASE-4101'])
        self.assertEqual(search_raw(self.db, 'staff_note:chargeback'), ['CASE-4101'])


class CompiledQuery(unittest.TestCase):
    def setUp(self):
        self.db = open_db()

    def test_expression_shape(self):
        self.assertEqual(compile_fts5('Refund damaged'), '{title body} : ("refund" AND "damaged")')
        self.assertEqual(compile_fts5('refund gift', mode='any'), '{title body} : ("refund" OR "gift")')
        self.assertEqual(compile_fts5('refu', prefix=True), '{title body} : ("refu" *)')

    def test_never_raises_a_syntax_error(self):
        hostile = ['"', '""', '(((', 'NEAR(', 'a:b:c', '^start', 'x AND', '{title}:y', '*', "'; DROP TABLE cases; --", 'refund "policy']
        for q in hostile:
            try:
                search(self.db, q)
            except QueryRejected:
                pass
            except sqlite3.OperationalError as e:
                self.fail(f'{q!r}: {e}')

    def test_operator_words_are_searched_as_words(self):
        self.assertEqual(search(self.db, 'refund OR gift'), [])
        self.assertEqual(search(self.db, 'refund gift', mode='any'), ['CASE-4101', 'CASE-4102', 'CASE-4103', 'CASE-4105'])

    def test_owned_columns_only(self):
        self.assertEqual(search(self.db, 'chargeback'), [])
        self.assertEqual(search(self.db, 'staff_note:chargeback'), [])
        self.assertEqual(search(self.db, 'hardcover'), ['CASE-4101'])

    def test_ordinary_text_now_works(self):
        self.assertEqual(search(self.db, 'C++ primer'), ['CASE-4106'])
        self.assertEqual(search(self.db, 'refund "policy'), ['CASE-4102', 'CASE-4105'])

    def test_empty_and_limits(self):
        with self.assertRaises(QueryRejected):
            compile_fts5('?? !!')
        self.assertEqual(compile_fts5(' '.join('w%d' % i for i in range(20))).count('"') // 2, 8)
        with self.assertRaises(ValueError):
            compile_fts5('refund', mode='phrase')


if __name__ == '__main__':
    unittest.main()
