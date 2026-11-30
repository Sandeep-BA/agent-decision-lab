"""Tests for the prompt-selection holdout example. Author: Sandeep Belgavi."""
import json, subprocess, sys, unittest
from pathlib import Path
from holdout import experiment, expected_max_normal, held_out_size, wilson, reuse_holdout

HERE = Path(__file__).resolve().parent


class HoldoutTests(unittest.TestCase):
    def test_example_output_matches_expected(self):
        out = subprocess.run([sys.executable, 'example.py'], cwd=HERE, capture_output=True, text=True, check=True).stdout
        self.assertEqual(json.loads(out), json.loads((HERE / 'expected.json').read_text(encoding='utf-8')))

    def test_reported_winner_is_biased_but_holdout_is_not(self):
        r = experiment([0.7] * 20, trials=400, seed=3)
        self.assertGreater(r['mean_reported_tuning_score'] - 0.7, 0.06)
        self.assertLess(abs(r['mean_held_out_score'] - 0.7), 0.01)

    def test_one_variant_has_no_selection_bias(self):
        r = experiment([0.7], trials=400, seed=3)
        self.assertLess(abs(r['tuning_score_minus_true_rate']), 0.01)

    def test_order_statistic_constants(self):
        self.assertAlmostEqual(expected_max_normal(2), 0.5642, places=3)
        self.assertAlmostEqual(expected_max_normal(20), 1.8675, places=3)

    def test_more_tuning_cases_pick_the_better_variant_more_often(self):
        few = experiment([0.7] * 19 + [0.75], n_tune=100, trials=400, seed=9)
        many = experiment([0.7] * 19 + [0.75], n_tune=400, trials=400, seed=9)
        self.assertGreater(many['picked_a_truly_best_variant'], few['picked_a_truly_best_variant'])

    def test_sizes_and_intervals(self):
        self.assertEqual(held_out_size(0.05), 323)
        lo, hi = wilson(210, 300)
        self.assertTrue(lo < 0.7 < hi)

    def test_reusing_the_holdout_inflates_again(self):
        self.assertGreater(reuse_holdout([0.7] * 20, rounds=5, trials=100), 0.04)


if __name__ == '__main__':
    unittest.main()
