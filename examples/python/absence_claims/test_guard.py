"""Tests for the absence guard. Author: Sandeep Belgavi."""
import json
import unittest
from pathlib import Path

import guard as g

NEED = {"year": 2026}


class GuardTest(unittest.TestCase):
    def test_first_page_never_supports_no(self):
        for n in range(2600, 2700):
            verdict, _ = g.settle(f"CASE-{n}", g.list_refunds(), NEED)
            self.assertEqual(verdict, g.FOUND if n < 2605 else g.UNSETTLED)

    def test_silent_tool_is_treated_as_incomplete(self):
        self.assertEqual(g.settle("CASE-9999", g.Envelope((), None))[0], g.UNSETTLED)

    def test_all_pages_settle_both_ways(self):
        env = g.read_all(g.list_refunds)
        self.assertEqual(len(env.items), 23)
        self.assertEqual(g.settle("CASE-2622", env, NEED)[0], g.FOUND)
        self.assertEqual(g.settle("CASE-2623", env, NEED)[0], g.ABSENT)

    def test_page_budget_leaves_it_unsettled(self):
        env = g.read_all(g.list_refunds, max_pages=2)
        self.assertEqual((len(env.items), env.complete), (10, False))
        self.assertEqual(g.settle("CASE-2690", env, NEED)[0], g.UNSETTLED)

    def test_wrong_scope_leaves_it_unsettled(self):
        env = g.read_all(lambda c: g.list_refunds(c, year=2025))
        self.assertEqual(g.settle("CASE-2690", env, NEED)[0], g.UNSETTLED)

    def test_release_blocks_unsupported_claims(self):
        self.assertFalse(g.release("no", g.UNSETTLED))
        self.assertFalse(g.release("yes", g.ABSENT))
        self.assertTrue(g.release("no", g.ABSENT))
        self.assertTrue(g.release("unknown", g.UNSETTLED))

    def test_recorded_models_answered_no_from_an_incomplete_page(self):
        counts = json.loads(Path(__file__).with_name("measured_ollama.json").read_text(encoding="utf-8"))["counts"]
        for model in counts.values():
            for variant in model.values():
                self.assertEqual(variant, {"missing": {"NO": 5}, "listed": {"YES": 5}})


if __name__ == "__main__":
    unittest.main()
