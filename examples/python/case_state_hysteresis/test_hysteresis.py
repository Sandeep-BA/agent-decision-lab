"""Expected-outcome tests for the case state guards. Author: Sandeep Belgavi. Run: python -m unittest -v"""
import unittest
import hysteresis as h


class Guards(unittest.TestCase):
    def setUp(self):
        self.s = h.scores()

    def test_fixture_is_deterministic_and_bounded(self):
        self.assertEqual(self.s, h.scores())
        self.assertEqual(len(self.s), 96)
        self.assertTrue(all(0 <= v <= 1 for v in self.s))
        self.assertEqual(self.s[49], 0.7992)

    def test_naive_threshold_flips(self):
        r = h.run(self.s, **h.PRESETS['naive'])
        self.assertEqual((r['transitions'], r['false_entries'], r['urgent_ticks_before_change']), (11, 4, 6))

    def test_hysteresis_cuts_churn_without_delay(self):
        r = h.run(self.s, **h.PRESETS['hysteresis'])
        self.assertEqual((r['transitions'], r['false_entries'], r['detection_delay_minutes']), (3, 1, 0))

    def test_confirmations_remove_false_entry_at_a_cost(self):
        r = h.run(self.s, **h.PRESETS['confirmed'])
        self.assertEqual((r['transitions'], r['false_entries'], r['detection_delay_minutes']), (1, 0, 25))

    def test_dwell_alone_prolongs_false_alarms(self):
        naive = h.run(self.s, **h.PRESETS['naive'])
        dwell = h.run(self.s, **h.PRESETS['dwell_only'])
        self.assertEqual(dwell['transitions'], 7)
        self.assertGreater(dwell['urgent_ticks_before_change'], naive['urgent_ticks_before_change'])

    def test_budget_freezes_and_escalates(self):
        r = h.run(self.s, **h.PRESETS['budget_only'])
        self.assertEqual((r['transitions'], r['frozen_at_tick'], r['final_state']), (4, 26, 'normal'))
        self.assertIsNone(r['detection_delay_minutes'])

    def test_invalid_thresholds_rejected(self):
        with self.assertRaises(ValueError):
            h.run(self.s, enter=0.6, exit=0.7)
        with self.assertRaises(ValueError):
            h.run(self.s, confirm=0)

    def test_quiet_series_never_transitions_with_guards(self):
        quiet = h.scores(after=0.68)
        r = h.run(quiet, **h.PRESETS['confirmed'])
        self.assertEqual(r['transitions'], 0)


if __name__ == '__main__':
    unittest.main()
