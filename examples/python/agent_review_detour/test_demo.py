"""Expected outcomes for the detour simulation. Author: Sandeep Belgavi."""
import itertools, unittest
from dataclasses import replace
from detour import Config, simulate
from demo import RESULTS


class DetourTests(unittest.TestCase):
    def test_default(self):
        r = RESULTS["default"]
        self.assertEqual((r["detoured"], r["max_queue"], r["caught"], r["escaped"], r["released"], r["end_tick"]), (19, 5, 4, 2, 1, 36))

    def test_hold(self):
        r = RESULTS["hold"]
        self.assertEqual((r["caught"], r["escaped"], r["overdue"], r["longest_wait"]), (5, 1, 3, 8))

    def test_every_decision(self):
        self.assertEqual((RESULTS["every_decision"]["released"], RESULTS["every_decision"]["caught"]), (12, 2))
        self.assertEqual((RESULTS["every_decision_hold"]["max_queue"], RESULTS["every_decision_hold"]["longest_wait"]), (16, 30))
        self.assertEqual(RESULTS["every_decision_10"]["caught"], 6)

    def test_exit_streak(self):
        r = RESULTS["exit_after_3"]
        self.assertEqual((r["detour_off_at"], r["caught"], r["escaped"]), (16, 3, 3))

    def test_invariants(self):
        for entry, tp, wait, pol, ex in itertools.product(["all", "refunds", "amount"], range(0, 21, 4), [1, 6, 30], ["release", "hold"], [0, 3]):
            r = simulate(replace(Config(), entry=entry, throughput=tp, max_wait=wait, timeout_policy=pol, exit_streak=ex))
            self.assertEqual(r["detoured"] + r["bypassed"], 30)
            self.assertEqual(r["caught"] + r["escaped"] + r["still_waiting_wrong"], 6)
            if pol == "release":
                self.assertLessEqual(r["longest_wait"], wait)


if __name__ == "__main__":
    unittest.main()
