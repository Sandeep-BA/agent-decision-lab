"""Tests for the refund specifications. Author: Sandeep Belgavi."""
import sqlite3
import unittest
from dataclasses import replace

from specs import AUTO_REFUND, FIXTURES, decide


class SpecTests(unittest.TestCase):
    def test_fixture_decisions(self):
        got = {d["case"]: (d["approved"], d["failed"]) for d in map(decide, FIXTURES)}
        self.assertEqual(got["CASE-8101"], (True, []))
        self.assertEqual(got["CASE-8102"], (False, ["within return window", "book unopened", "arrived damaged"]))
        self.assertEqual(got["CASE-8103"], (False, ["refund not above order total"]))
        self.assertEqual(got["CASE-8104"], (False, ["fewer than 3 refunds this year", "refund at most 2000"]))

    def test_every_clause_reported_not_just_first(self):
        d = decide(FIXTURES[3])
        self.assertEqual(len(d["failed"]), 2)
        self.assertTrue(any(line.startswith("FAIL") for line in d["explanation"]))

    def test_member_window_is_longer(self):
        p = replace(FIXTURES[1], condition="unopened", customer_tier="member")
        self.assertTrue(decide(p)["approved"])

    def test_sql_matches_in_memory_check(self):
        db = sqlite3.connect(":memory:")
        db.execute("CREATE TABLE refund_proposals (case_id TEXT, order_total REAL, refund REAL, delivered_on INTEGER,"
                   " decided_on INTEGER, condition TEXT, refunds_this_year INTEGER, customer_tier TEXT)")
        for p in FIXTURES:
            db.execute("INSERT INTO refund_proposals VALUES (?,?,?,?,?,?,?,?)",
                       (p.case_id, p.order_total, p.refund, p.delivered_on.toordinal(), p.decided_on.toordinal(),
                        p.condition, p.refunds_this_year, p.customer_tier))
        rows = {r[0] for r in db.execute("SELECT case_id FROM refund_proposals WHERE " + AUTO_REFUND.sql())}
        self.assertEqual(rows, {p.case_id for p in FIXTURES if AUTO_REFUND.check(p).ok})


if __name__ == "__main__":
    unittest.main()
