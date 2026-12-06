"""Watchdog model outcomes and invariants. Author: Sandeep Belgavi."""
import itertools, unittest
from demo import RESULT
from watchdog import simulate


class WatchdogTests(unittest.TestCase):
    def test_default_cancels(self):
        r = RESULT["default_2_4_2"]
        self.assertEqual((r["outcome"], r["cancelled_at_s"], r["missed_events"], r["last_bytes_at_s"]), ("cancelled_no_progress", 370, 2, 60))

    def test_fixed_completes(self):
        self.assertEqual(RESULT["fixed_2_4_3"]["outcome"], "pulled")
        self.assertEqual(RESULT["fixed_2_4_3"]["finished_at_s"], 402.15)

    def test_other_conditions(self):
        self.assertEqual(RESULT["gap_400ms"]["outcome"], "pulled")
        self.assertEqual(RESULT["timeout_off"]["outcome"], "pulled_with_leaked_counter")
        self.assertEqual(RESULT["small_image"]["finished_at_s"], 34.15)

    def test_invariants(self):
        for v, layers, gap, poll, to in itertools.product(["2.4.2", "2.4.3"], ["model", "small"], range(0, 1001, 100), [100, 300, 700], [0, 20, 300]):
            r = simulate(v, layers, gap, poll, to)
            if v == "2.4.3":
                self.assertEqual(r["active_at_end"], 0)
            if gap >= poll:
                self.assertEqual(r["missed_events"], 0)
            if to == 0:
                self.assertIsNone(r["cancelled_at_s"])


if __name__ == "__main__":
    unittest.main()
