"""Tests for the approval delegation companion. Author: Sandeep Belgavi."""
import json
import unittest
from pathlib import Path

import delegation as d


class DelegationTest(unittest.TestCase):
    def test_checked_resolver_never_breaks_a_rule(self):
        for p in d.grid():
            if p["resolver"] == "checked":
                self.assertEqual(d.violations(d.resolve(**p), p["shape"], p["amount"], p["day"]), [], p)

    def test_naive_resolver_breaks_rules_in_24_of_180_settings(self):
        bad = [p for p in d.grid() if p["resolver"] == "naive" and d.violations(d.resolve(**p), p["shape"], p["amount"], p["day"])]
        self.assertEqual(len(bad), 24)

    def test_limit_is_the_smallest_in_the_chain(self):
        self.assertEqual(d.resolve("chain", 850, resolver="naive")["approver"], "Dinky")
        r = d.resolve("chain", 850)
        self.assertEqual((r["approver"], r["limit"], r["reason"]), (None, 800, "the amount is above the limit"))

    def test_cycle_ends_and_goes_to_the_queue(self):
        self.assertEqual(d.resolve("cycle", resolver="naive")["outcome"], "not resolved")
        self.assertEqual(d.resolve("cycle")["reason"], "the next delegation returns to Geetha")

    def test_requester_is_never_the_approver(self):
        self.assertEqual(d.resolve("to_requester", resolver="naive")["approver"], d.REQUESTER)
        self.assertIsNone(d.resolve("to_requester")["approver"])

    def test_dates_and_depth(self):
        self.assertEqual([d.resolve("chain", 600, day)["approver"] for day in (4, 6, 8, 12)], ["Geetha", "Jenya", "Dinky", "Geetha"])
        self.assertEqual(d.resolve("chain", 600, 8, 1)["reason"], "the chain is longer than the allowed depth")

    def test_invalid_settings_are_refused(self):
        for bad in ({"shape": "loop"}, {"resolver": "x"}, {"amount": 0}, {"day": 21}, {"depth": 5}):
            with self.assertRaises(ValueError):
                d.resolve(**bad)

    def test_vectors_are_current(self):
        self.assertEqual(json.loads((d.HERE / "vectors.json").read_text(encoding="utf-8")), json.loads(json.dumps(d.vectors())))


if __name__ == "__main__":
    unittest.main()
