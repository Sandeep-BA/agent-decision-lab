"""Tests for the timing wheel model. Author: Sandeep Belgavi."""
import json
import unittest
from pathlib import Path

import wheel as w


class WheelTest(unittest.TestCase):
    def test_never_early_and_at_most_one_tick_late_without_blocking(self):
        for tick in range(5, 501, 5):
            for f in w.simulate(tick)["fired"]:
                self.assertTrue(0 < f["late"] <= tick, (tick, f))

    def test_slots_change_work_not_lateness(self):
        few, many = w.simulate(slots=2), w.simulate(slots=64)
        self.assertEqual([f["late"] for f in few["fired"]], [f["late"] for f in many["fired"]])
        self.assertEqual((few["skipped"], many["skipped"]), (20, 0))

    def test_blocked_callback_delays_later_timers(self):
        r = w.simulate(block=400)
        self.assertEqual((r["worst"], r["over"], r["bad"]), (450, 5, True))

    def test_cancelled_timers_do_not_fire(self):
        r = w.simulate(cancelled=3)
        self.assertEqual(len(r["fired"]), len(w.DELAYS) - 3)
        self.assertEqual(r["ticks"], 4)

    def test_every_timer_fires_exactly_once(self):
        for slots in (2, 4, 8, 16, 32, 64):
            self.assertEqual(sorted(f["delay"] for f in w.simulate(17, slots)["fired"]), w.DELAYS)

    def test_settings_out_of_range_are_refused(self):
        for bad in ({"tick": 4}, {"slots": 7}, {"block": -1}, {"cancelled": 5}):
            with self.assertRaises(ValueError):
                w.simulate(**bad)

    def test_vectors_are_current(self):
        self.assertEqual(json.loads(Path(__file__).with_name("vectors.json").read_text()), json.loads(json.dumps(w.vectors())))

    def test_model_agrees_with_the_recorded_netty_run(self):
        """Within 25 ms: the model has no thread wake-up delay, a real timer does."""
        import re
        path = Path(__file__).resolve().parents[2] / "java" / "hashed_wheel_timer" / "measured_wheel.txt"
        for line, settings in (("run 1", {}), ("callback sleeps", {"block": 400}), ("tick=20", {"tick": 20})):
            row = next(x for x in path.read_text(encoding="utf-8").splitlines() if x.startswith("wheel") and line in x)
            measured = {int(d): int(v) for d, v in re.findall(r"(\d+)=(\d+)", row[row.index("{"):])}
            model = {f["delay"]: f["late"] for f in w.simulate(**settings)["fired"]}
            for delay, late in measured.items():
                self.assertLess(abs(late - model[delay]), 25, (line, delay))


if __name__ == "__main__":
    unittest.main()
