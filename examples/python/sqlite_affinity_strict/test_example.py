"""Author: Sandeep Belgavi. Expected SQLite behaviour (recorded with SQLite 3.49.1 in CPython 3.13.5)."""
import sqlite3
import unittest

import example

R = example.probe()


class SqliteAffinity(unittest.TestCase):
    def test_integer_column_keeps_text_it_cannot_convert(self):
        self.assertEqual(R["stored"][1][2:4], ["two", "text"])

    def test_leading_zero_is_lost_and_reals_become_integers(self):
        self.assertEqual([r[0] for r in R["stored"]], [1001, 1002, 1003, 1004])
        self.assertEqual(R["stored"][3][2:4], [4.5, "real"])

    def test_text_column_stores_numbers_as_text(self):
        self.assertEqual([r[4] for r in R["stored"]], ["1001", "1002", "B-7", "7.0"])

    def test_aggregates_and_ordering_with_mixed_types(self):
        self.assertEqual(R["sum_qty"], (9.5, 9.5))
        self.assertEqual(R["order_by_qty"], [2, 3, 4.5, "two"])

    def test_affinity_applies_only_when_a_column_is_compared(self):
        self.assertEqual((R["where_qty_eq_2_text"], R["where_sku_eq_1001_int"]), (1, 1))
        self.assertEqual(R["literal_compare"], (0, 1, 0))

    def test_check_constraint_runs_after_conversion(self):
        c = R["check_typeof"]
        self.assertEqual((c["3"], c["'3'"], c["3.0"]), ("accepted", "accepted", "accepted"))
        self.assertTrue(c["'three'"].startswith("IntegrityError") and c["3.5"].startswith("IntegrityError"))

    @unittest.skipIf(sqlite3.sqlite_version_info < (3, 37, 0), "STRICT tables need SQLite 3.37.0 or newer")
    def test_strict_tables(self):
        s = R["strict"]
        self.assertEqual(s["int text digits"][1:3], [1001, "integer"])
        self.assertIn("cannot store TEXT value in INTEGER column", s["qty word"][0])
        self.assertIn("cannot store REAL value in INTEGER column", s["qty 4.5"][0])
        self.assertEqual(s["qty 4.0"][3:5], [4, "integer"])
        self.assertEqual(s["sku int"][5:7], ["1001", "text"])
        self.assertEqual(s["price text 1e2"][7:9], [100.0, "real"])
        self.assertIn("unknown datatype", R["strict_datetime"])


if __name__ == "__main__":
    unittest.main()
