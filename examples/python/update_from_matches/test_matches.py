"""Tests against a live PostgreSQL. Author: Sandeep Belgavi. Skipped when no database is reachable."""
import unittest

import psycopg

from matches import JOIN, LATEST, MERGE, PRECHECK, SCALAR, SUBQUERY, connect, load, run

try:
    DB = connect()
except psycopg.OperationalError:
    DB = None


@unittest.skipIf(DB is None, "no PostgreSQL at DATABASE_URL")
class MatchTests(unittest.TestCase):
    @classmethod
    def tearDownClass(cls):
        DB.execute("DROP SCHEMA match_demo CASCADE")
        DB.close()

    def setUp(self):
        load(DB, [1, 2, 3, 4])

    def test_the_join_updates_each_case_once_and_the_value_varies(self):
        seen = set()
        for order in ([1, 2, 3, 4], [3, 2, 1, 4], [2, 1, 3, 4]):
            load(DB, order)
            r = run(DB, JOIN, "nested loop")
            self.assertEqual(r["rows"], 2)
            seen.add(r["values"][0])
        self.assertEqual(len(seen), 3)

    def test_latest_note_does_not_depend_on_order(self):
        for order in ([1, 2, 3, 4], [3, 2, 1, 4], [4, 1, 3, 2]):
            load(DB, order)
            self.assertEqual(run(DB, LATEST), {"rows": 2, "values": ["replacement sent", "opened", None]})

    def test_correlated_subquery_touches_every_case(self):
        DB.execute("UPDATE cases SET last_note = 'kept' WHERE case_id = 3")
        try:
            self.assertEqual(run(DB, LATEST)["values"][2], "kept")
            self.assertEqual(run(DB, SUBQUERY), {"rows": 3, "values": ["replacement sent", "opened", None]})
        finally:
            DB.execute("UPDATE cases SET last_note = NULL")

    def test_merge_and_scalar_subquery_refuse(self):
        self.assertEqual(run(DB, MERGE)["error"], "21000")
        self.assertEqual(run(DB, SCALAR)["error"], "21000")

    def test_precheck_names_the_case(self):
        self.assertEqual(DB.execute(PRECHECK).fetchall(), [(1, 3)])


if __name__ == "__main__":
    unittest.main()
