"""Tests for the team-budget model. Author: Sandeep Belgavi."""
import json, subprocess, sys, unittest
from pathlib import Path
from budget import e_max, predicted_gain, expected_best, break_even_mean_gap, choose_size

HERE = Path(__file__).resolve().parent


class BudgetTests(unittest.TestCase):
    def test_example_output_matches_expected(self):
        out = subprocess.run([sys.executable, 'example.py'], cwd=HERE, capture_output=True, text=True, check=True).stdout
        self.assertEqual(json.loads(out), json.loads((HERE / 'expected.json').read_text(encoding='utf-8')))

    def test_known_order_statistics(self):
        self.assertAlmostEqual(e_max(2), 0.5642, places=3)   # 1/sqrt(pi)
        self.assertAlmostEqual(e_max(3), 0.8463, places=3)
        self.assertAlmostEqual(e_max(10), 1.5388, places=3)

    def test_reproduces_two_published_predictions_to_one_decimal(self):
        self.assertAlmostEqual(predicted_gain((52.1, 11.8), (79.0, 8.5), 100, 10)['gain_pct'], 12.7, places=1)
        self.assertAlmostEqual(predicted_gain((0.724, 0.712), (1.334, 0.646), 100, 10)['gain_pct'], -7.2, places=1)

    def test_one_big_team_gets_no_variance_gain(self):
        self.assertEqual(expected_best(60.0, 9.0, 100, 100), 60.0)

    def test_break_even_gap_shrinks_relative_to_budget_growth(self):
        self.assertLess(break_even_mean_gap(10, 1000, 10) - break_even_mean_gap(10, 100, 10), 3)

    def test_budget_must_divide(self):
        with self.assertRaises(ValueError):
            expected_best(1, 1, 100, 7)

    def test_ranking(self):
        top = choose_size({1: (35, 12), 10: (62, 9), 100: (60, 0)}, 100)[0]
        self.assertEqual(top['team_size'], 10)


if __name__ == '__main__':
    unittest.main()
