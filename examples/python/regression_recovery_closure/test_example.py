"""Expected outcomes for this example. Author: Sandeep Belgavi."""
import json
import unittest

import example
import model


class RecoveryClosure(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = example.main()

    def test_matches_recorded_output(self):
        with open('expected.json', encoding='utf-8') as f:
            self.assertEqual(json.loads(json.dumps(self.r)), json.load(f))

    def test_closing_at_merge_hides_regressions(self):
        m = self.r['close_on_merge']
        self.assertEqual((m['resolved'], m['closed_while_regressed'], m['hidden_regression_pct_points']), (40, 16, 147.3))

    def test_measuring_closes_nothing_still_regressed(self):
        m = self.r['measured']
        self.assertEqual((m['closed_while_regressed'], m['follow_ups_opened'], m['back_to_investigation']), (0, 17, 4))
        self.assertGreater(m['mean_hours_onset_to_close'], self.r['close_on_merge']['mean_hours_onset_to_close'])

    def test_short_window_lets_noise_close_two_tasks(self):
        m = self.r['measured_short_window']
        self.assertEqual((m['closed_while_regressed'], m['misjudged_by_measurement']), (2, 11))

    def test_expired_baselines_cannot_be_verified(self):
        self.assertEqual(self.r['measured_short_retention']['cannot_verify'], 14)
        self.assertEqual(self.r['measured_slow_deploys']['cannot_verify'], 12)

    def test_every_task_lands_in_exactly_one_state(self):
        for name in model.PRESETS:
            m = model.run_preset(name)['metrics']
            if m['policy'] == 'measured':
                self.assertEqual(m['resolved'] + m['follow_ups_opened'] + m['back_to_investigation'] + m['cannot_verify'], m['tasks'], name)

    def test_rejects_bad_input(self):
        with self.assertRaises(ValueError):
            model.run(dict(model.BASE, partial_pct=60))
        with self.assertRaises(ValueError):
            model.run(dict(model.BASE, policy='close_when_green'))


if __name__ == '__main__':
    unittest.main()
