"""Tests for the SQS to Lambda throttle model. Author: Sandeep Belgavi."""
import json
import unittest
from pathlib import Path

from sim import simulate

HERE = Path(__file__).parent


class ThrottleSim(unittest.TestCase):
    def test_expected_output_matches(self):
        expected = json.loads((HERE / "expected_output.json").read_text(encoding="utf-8"))
        scenarios = json.loads((HERE / "scenarios.json").read_text(encoding="utf-8"))["scenarios"]
        for s in scenarios:
            self.assertEqual(simulate(s["params"]), expected[s["name"]], s["name"])

    def test_reserved_only_dead_letters_healthy_messages(self):
        r = simulate()
        self.assertEqual((r["dead_lettered"], r["processed"], r["receives"]), (500, 1000, 3250))
        self.assertEqual((r["drained_at"], r["first_dead_letter_at"]), (120, 102))

    def test_max_concurrency_at_reserved_prevents_throttling(self):
        r = simulate({"max_concurrency": 5})
        self.assertEqual(r["outcome"], "no_throttling")
        self.assertEqual(r["receives"], 1500)

    def test_higher_receive_count_costs_receives(self):
        r = simulate({"max_receive_count": 5})
        self.assertEqual((r["dead_lettered"], r["receives"]), (0, 4000))

    def test_conservation(self):
        for params in ({}, {"backoff": "none"}, {"messages": 3000, "max_receive_count": 1}, {"reserved": 50}):
            r = simulate(params)
            n = params.get("messages", 1500)
            self.assertEqual(r["processed"] + r["dead_lettered"], n, params)
            self.assertGreaterEqual(r["receives"], r["processed"])

    def test_warning_when_cap_above_reserved(self):
        self.assertTrue(simulate({"max_concurrency": 10})["warnings"])
        self.assertFalse(simulate({"max_concurrency": 5})["warnings"])

    def test_validation(self):
        for bad in ({"max_concurrency": 1}, {"visibility_timeout": 5, "function_seconds": 6},
                    {"messages": 75}, {"backoff": "random"}, {"batch_size": 11}):
            with self.assertRaises(ValueError):
                simulate(bad)


if __name__ == "__main__":
    unittest.main()
