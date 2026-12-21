"""Expected outcomes for the late-event example. Author: Sandeep Belgavi. Run: python -m unittest -v"""
import unittest

import watermark as w


class LateEvents(unittest.TestCase):
    def test_default_table(self):
        got = {p: w.run(p) for p in ("on_arrival", "fixed_wait", "watermark")}
        self.assertEqual([got[p]["wrong_first_decisions"] for p in got], [109, 4, 4])
        self.assertEqual([got[p]["wrong_after_amendments"] for p in got], [109, 4, 0])
        self.assertEqual(got["watermark"]["amendments"], 4)
        self.assertEqual(got["watermark"]["median_minutes_after_window"], 9)

    def test_amendments_repair_every_late_report(self):
        for seed in range(1, 31):
            for lateness in (0, 6, 12):
                r = w.run("watermark", seed=seed, lateness=lateness)
                self.assertEqual(r["wrong_after_amendments"], 0, (seed, lateness))
                self.assertEqual(r["amendments"], r["wrong_first_decisions"], (seed, lateness))

    def test_lateness_at_least_the_largest_delay_is_never_wrong(self):
        for seed in range(1, 31):
            self.assertEqual(w.run("watermark", seed=seed, lateness=40)["wrong_first_decisions"], 0, seed)

    def test_no_late_events_no_difference(self):
        r = {p: w.run(p, tail_share=0.0, max_delay=0) for p in ("fixed_wait", "watermark")}
        self.assertEqual([r[p]["wrong_first_decisions"] for p in r], [0, 0])
        self.assertGreater(w.run("on_arrival", tail_share=0.0, max_delay=0)["wrong_first_decisions"], 0)

    def test_truth_ignores_reports_outside_the_window(self):
        evs = [{"case": "CASE-1", "kind": "return_scanned", "event_time": 0, "arrival": 0},
               {"case": "CASE-1", "kind": "damage_reported", "event_time": 16, "arrival": 16}]
        self.assertEqual(w.truth(evs), {"CASE-1": "full"})


if __name__ == "__main__":
    unittest.main()
