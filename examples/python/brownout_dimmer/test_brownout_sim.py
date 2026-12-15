"""Tests for the brownout simulation. Author: Sandeep Belgavi."""
import itertools
import json
import unittest
from pathlib import Path

import brownout_sim as b


class BrownoutTests(unittest.TestCase):
    def test_recorded_output(self):
        expected = json.loads(Path(__file__).with_name("expected_output.json").read_text(encoding="utf-8"))
        self.assertEqual([b.simulate(m) for m in b.MODES], expected)

    def test_article_table(self):
        rows = {m: b.simulate(m) for m in b.MODES}
        got = {m: (r["rejected"], r["still_queued"], r["max_wait"], r["optional_skipped"]) for m, r in rows.items()}
        self.assertEqual(got, {"none": (0, 76, 36, 0), "shed": (88, 0, 26, 0),
                               "brownout": (0, 0, 16, 224), "brownout_shed": (5, 0, 16, 224)})
        self.assertEqual(rows["brownout"]["optional_run"] + rows["brownout"]["optional_skipped"], 960)

    def test_no_incident_means_no_degradation(self):
        r = b.simulate("brownout", slowdown=1)
        self.assertEqual((r["outcome"], r["optional_skipped"], r["min_dimmer"]), ("normal", 0, 100))

    def test_dimmer_share_is_exact(self):
        d = b.Dimmer(percent=40)
        self.assertEqual(sum(d.admit_optional() for _ in range(100)), 40)

    def test_dimmer_hysteresis(self):
        d = b.Dimmer()
        self.assertEqual(d.control(11, 10, 20), 80)   # above target: lower
        self.assertEqual(d.control(7, 10, 20), 80)    # between half and target: hold
        self.assertEqual(d.control(4, 10, 20), 100)   # below half: raise

    def test_invariants_over_a_grid(self):
        for mode, arrivals, slots, slowdown in itertools.product(b.MODES, (2, 4, 8), (8, 24), (1, 2, 4)):
            r = b.simulate(mode, arrivals=arrivals, slots=slots, slowdown=slowdown)
            self.assertEqual(r["arrived"], arrivals * 240)
            self.assertEqual(r["arrived"], r["started"] + r["rejected"] + r["still_queued"])
            if mode in ("none", "shed"):
                self.assertEqual(r["optional_skipped"], 0)
            if mode in ("none", "brownout"):
                self.assertEqual(r["rejected"], 0)

    def test_input_validation(self):
        with self.assertRaises(ValueError):
            b.simulate("panic")
        with self.assertRaises(ValueError):
            b.simulate("none", slots=0)
        with self.assertRaises(ValueError):
            b.simulate("none", incident_start=100, incident_end=50)


if __name__ == "__main__":
    unittest.main()
