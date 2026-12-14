"""Tests for the per-case serialization simulation. Author: Sandeep Belgavi."""
import json
import unittest
from pathlib import Path

import case_groups as c

SCENARIOS = {"default": {}, "hot": {"hot_updates": 6, "gap": 1, "run_seconds": 10}, "one_worker": {"workers": 1}}


class CaseGroupTests(unittest.TestCase):
    def test_recorded_output(self):
        expected = json.loads(Path(__file__).with_name("expected_output.json").read_text(encoding="utf-8"))
        for row in expected:
            r = c.simulate(row["policy"], **SCENARIOS[row["scenario"]])
            self.assertEqual({k: r[k] for k in r if k != "trace"}, {k: v for k, v in row.items() if k != "scenario"})

    def test_free_policy_decides_on_stale_input(self):
        r = c.simulate("free")
        self.assertEqual((r["overlapping_runs"], r["stale_decisions"], r["max_wait"]), (2, 2, 3))

    def test_per_case_removes_stale_decisions_at_the_cost_of_waiting(self):
        r = c.simulate("per_case", hot_updates=6, gap=1, run_seconds=10)
        self.assertEqual((r["stale_decisions"], r["max_wait"], r["finished_at"]), (0, 45, 60))

    def test_coalescing_absorbs_queued_updates(self):
        r = c.simulate("per_case_coalesce", hot_updates=6, gap=1, run_seconds=10)
        self.assertEqual((r["runs"], r["events_absorbed"], r["max_wait"]), (5, 4, 9))

    def test_invariants_over_a_grid(self):
        for p in c.POLICIES:
            for cases in (1, 3, 12):
                for hot in (1, 4, 12):
                    for gap in (0, 2, 30):
                        for run in (1, 6, 60):
                            for w in (1, 4, 12):
                                r = c.simulate(p, cases, hot, gap, run, w)
                                self.assertEqual(r["unfinished_events"], 0)
                                self.assertEqual(r["runs"] + r["events_absorbed"], r["events"])
                                self.assertLessEqual(r["stale_decisions"], r["overlapping_runs"])
                                if p != "free":
                                    self.assertEqual((r["overlapping_runs"], r["stale_decisions"]), (0, 0))

    def test_inputs_are_validated(self):
        with self.assertRaises(ValueError):
            c.simulate("random")
        with self.assertRaises(ValueError):
            c.simulate("free", workers=0)


if __name__ == "__main__":
    unittest.main()
