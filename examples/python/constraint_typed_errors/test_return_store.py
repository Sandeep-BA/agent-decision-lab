"""Tests for return_store.py. Author: Sandeep Belgavi."""
import sqlite3
import tempfile
import unittest
from pathlib import Path

import return_store as rs


class ReturnStoreTest(unittest.TestCase):
    def setUp(self):
        self.conn = rs.connect()

    def test_script_codes(self):
        codes = [r['code'] for r in rs.run()][:-1]
        self.assertEqual(codes, ['CREATED', 'OPEN_RETURN_EXISTS', 'RETURN_EXCEEDS_ORDERED', 'REFUND_EXCEEDS_PAID',
                                 'RETURN_QTY_NOT_POSITIVE', 'UNKNOWN_ORDER_LINE', 'CREATED'])

    def test_refused_writes_leave_no_rows(self):
        self.assertEqual(rs.run()[-1]['code'], 'R-1,R-7')

    def test_unique_violation_names_columns_not_index(self):
        rs.propose_return(self.conn, 'R-1', 'L-1', 1, 100)
        with self.assertRaises(sqlite3.IntegrityError) as cm:
            self.conn.execute("INSERT INTO book_return VALUES ('R-9', 'L-1', 1, 100, 'open')")
        self.assertIn('book_return.line_id', str(cm.exception))
        self.assertNotIn('ux_one_open_return_per_line', str(cm.exception))

    def test_closed_return_frees_the_line(self):
        rs.propose_return(self.conn, 'R-1', 'L-1', 1, 100)
        self.conn.execute("UPDATE book_return SET status = 'refunded' WHERE return_id = 'R-1'")
        self.assertEqual(rs.propose_return(self.conn, 'R-2', 'L-1', 1, 100)['code'], 'CREATED')

    def test_cumulative_quantity_and_refund(self):
        self.assertTrue(rs.propose_return(self.conn, 'R-1', 'L-2', 1, 761)['ok'])
        self.conn.execute("UPDATE book_return SET status = 'refunded' WHERE return_id = 'R-1'")
        self.assertEqual(rs.propose_return(self.conn, 'R-2', 'L-2', 2, 761)['code'], 'RETURN_EXCEEDS_ORDERED')
        self.assertEqual(rs.propose_return(self.conn, 'R-3', 'L-2', 1, 762)['code'], 'REFUND_EXCEEDS_PAID')
        self.assertEqual(rs.propose_return(self.conn, 'R-4', 'L-2', 1, 761)['code'], 'CREATED')

    def test_busy_store_is_retryable(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = str(Path(tmp) / 'store.db')
            a = rs.connect(path)
            b = sqlite3.connect(path, isolation_level=None, timeout=0)
            b.execute('PRAGMA foreign_keys = ON')
            a.execute('BEGIN IMMEDIATE')
            res = rs.propose_return(b, 'R-1', 'L-1', 1, 100)
            a.execute('ROLLBACK')
            self.assertEqual(res['code'], 'STORE_BUSY')
            self.assertTrue(res['retryable'])
            self.assertEqual(rs.propose_return(b, 'R-1', 'L-1', 1, 100)['code'], 'CREATED')
            a.close()
            b.close()

    def test_unclassified_error_stops(self):
        res = rs.classify(sqlite3.OperationalError('disk I/O error'))
        self.assertEqual(res['code'], 'UNCLASSIFIED')
        self.assertFalse(res['retryable'])


if __name__ == '__main__':
    unittest.main()
