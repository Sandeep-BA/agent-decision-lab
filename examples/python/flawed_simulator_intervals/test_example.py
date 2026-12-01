"""Expected outcomes for this example. Author: Sandeep Belgavi."""
import json
import unittest

import example
import model


class ExampleTest(unittest.TestCase):
    def setUp(self):
        self.result = json.loads(json.dumps(example.main()))

    def test_matches_recorded_output(self):
        with open('expected.json', encoding='utf-8') as f:
            self.assertEqual(self.result, json.load(f))

    def test_paper_worked_scores(self):
        self.assertEqual(self.result['paper_rows'], {'0.68-0.72': 0.025, '0.35-1.4': 0.602, '0.8-1.75': 2.66, '1.15-1.25': 8.66})

    def test_widening_does_not_rescue_a_biased_pool(self):
        a, b = self.result['presets']['pool_all_mixed'], self.result['presets']['pool_all_widened']
        self.assertEqual((a['coverage_pct'], b['coverage_pct']), (0.0, 0.0))
        self.assertEqual(a['median_abs_error_pct'], b['median_abs_error_pct'])

    def test_where_you_measure_matters(self):
        p = self.result['presets']
        self.assertGreater(p['gentle_only']['coverage_pct'], 70)
        self.assertGreater(p['extrapolate_zero']['coverage_pct'], 95)
        self.assertLess(p['extrapolate_zero']['geometric_mean_interval_score'], p['pool_all_mixed']['geometric_mean_interval_score'] / 30)

    def test_more_gentle_repeats_shrink_intervals_faster_than_bias(self):
        self.assertLess(self.result['presets']['gentle_design_more_repeats']['coverage_pct'], self.result['presets']['gentle_only']['coverage_pct'])

    def test_correct_simulator_is_calibrated(self):
        m = model.run(dict(model.BASE, wrong_share_pct=0, tasks=200, seed=7))['metrics']
        self.assertTrue(88 <= m['coverage_pct'] <= 99, m['coverage_pct'])


if __name__ == '__main__':
    unittest.main()
