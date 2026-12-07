"""Step a fake wall clock and check both timeout helpers. Author: Sandeep Belgavi."""
import unittest
from demo import RESULTS
from timeouts import run


def by_case(rows):
    return {r["case"]: r for r in rows}


class ClockTests(unittest.TestCase):
    def test_forward_step_cancels_early(self):
        r = by_case(RESULTS["wall_forward_60"])
        self.assertEqual((r["CASE-8102"]["result"], r["CASE-8102"]["ended_at_s"]), ("timed out", 20.0))
        self.assertEqual((r["CASE-8104"]["result"], r["CASE-8104"]["ended_at_s"]), ("false timeout", 20.0))
        self.assertEqual(sum(x["downstream_after_cancel_s"] for x in RESULTS["wall_forward_60"] if x["case"] in ("CASE-8102", "CASE-8104")), 35.0)

    def test_backward_step_overruns(self):
        r = by_case(RESULTS["wall_backward_60"])
        self.assertEqual((r["CASE-8102"]["result"], r["CASE-8102"]["ended_at_s"], r["CASE-8102"]["seconds_past_budget"]), ("done", 45.0, 11.0))

    def test_small_step_still_false_timeout(self):
        self.assertEqual(by_case(RESULTS["wall_forward_10"])["CASE-8104"]["ended_at_s"], 35.0)

    def test_monotonic_ignores_steps(self):
        expected = {"CASE-8102": ("timed out", 34.0), "CASE-8106": ("timed out", 60.0)}
        for step in (-600, -60, 0, 10, 60, 600):
            rows = by_case(run("monotonic", step_by=step))
            self.assertEqual({c: (r["result"], r["ended_at_s"]) for c, r in rows.items() if r["result"] != "done"}, expected)

    def test_calls_after_the_step_are_unaffected(self):
        for clock in ("wall", "monotonic"):
            r = by_case(run(clock, step_at=20, step_by=60))
            self.assertEqual(r["CASE-8105"]["result"], "done")
            self.assertEqual(r["CASE-8106"]["ended_at_s"], 60.0)

    def test_propagation(self):
        b = RESULTS["downstream_budget"]
        self.assertEqual((b["remaining"], b["absolute_ahead_45"], b["absolute_behind_20"]), (29.5, -15.5, 49.5))
        self.assertEqual(RESULTS["overrun_absolute_behind_20"], 14.0)


if __name__ == "__main__":
    unittest.main()
