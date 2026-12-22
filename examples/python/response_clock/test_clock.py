"""Tests for the response clock. Author: Sandeep Belgavi."""
import random
import unittest

from clock import CASE_9421, RULES, elapsed, make_case, report, unsupported_pauses


class ClockTests(unittest.TestCase):
    def test_worked_case(self):
        self.assertEqual({r: elapsed(CASE_9421, r, 660) for r in RULES}, {"status": 180, "evidence": 540, "wall": 660})
        self.assertEqual(unsupported_pauses(CASE_9421), ["e6"])

    def test_status_changes_never_move_the_evidence_clock(self):
        rng = random.Random(5)
        for n in range(500):
            ev = make_case(rng, n, 0.5)
            extra = [{"id": f"x{i}", "at": rng.randint(0, ev[-1]["at"]), "type": "status_set",
                      "status": rng.choice(["waiting_customer", "in_progress"])} for i in range(4)]
            self.assertEqual(elapsed(ev, "evidence", 10**6), elapsed(ev + extra, "evidence", 10**6))

    def test_order_and_redelivery_do_not_matter(self):
        rng = random.Random(6)
        for n in range(300):
            ev = make_case(rng, n, 0.5)
            mixed = ev + rng.sample(ev, k=min(3, len(ev)))
            rng.shuffle(mixed)
            for r in RULES:
                self.assertEqual(elapsed(ev, r, 10**6), elapsed(mixed, r, 10**6))

    def test_clock_never_runs_backwards(self):
        rng = random.Random(7)
        for n in range(200):
            ev = make_case(rng, n, 0.5)
            for r in RULES:
                values = [elapsed(ev, r, m) for m in range(0, ev[-1]["at"] + 50, 17)]
                self.assertEqual(values, sorted(values))

    def test_reopened_case_continues(self):
        ev = CASE_9421 + [{"id": "e9", "at": 900, "type": "reopened"}]
        self.assertEqual(elapsed(ev, "evidence", 950), 590)

    def test_without_the_habit_both_rules_agree(self):
        r = report(500, 0.0)
        self.assertEqual((r["hidden"], r["flagged"]), (0, 0))
        self.assertEqual(r["late"]["status"], r["late"]["evidence"])

    def test_unknown_rule(self):
        with self.assertRaises(ValueError):
            elapsed(CASE_9421, "counter", 10)


if __name__ == "__main__":
    unittest.main()
