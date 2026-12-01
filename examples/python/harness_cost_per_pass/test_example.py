"""Expected outcomes for this example. Author: Sandeep Belgavi."""
import json
import unittest

import example
import harness


class ExampleTest(unittest.TestCase):
    def setUp(self):
        self.result = json.loads(json.dumps(example.main()))

    def test_matches_recorded_output(self):
        with open('expected.json', encoding='utf-8') as f:
            self.assertEqual(self.result, json.load(f))

    def test_definitions(self):
        c = self.result['models']['model_b']['cells']['h_loop']
        self.assertAlmostEqual(c['cost_per_pass'], c['avg_cost_per_task'] / c['pass_rate'], places=3)

    def test_best_value_and_its_stability(self):
        a, b = self.result['models']['model_a'], self.result['models']['model_b']
        self.assertEqual((a['best_value'], b['best_value'], b['highest_pass_rate']), ('h_lean', 'h_lean', 'h_loop'))
        self.assertGreaterEqual(a['bootstrap_win_pct']['h_lean'], 99.0)
        self.assertLess(b['bootstrap_win_pct']['h_lean'], 60.0)

    def test_rule_prefers_a_clearly_better_pass_rate(self):
        cells = {'x': {'cost_per_pass': 1.0, 'pass_rate': 0.50}, 'y': {'cost_per_pass': 1.25, 'pass_rate': 0.56}}
        self.assertEqual(harness.best_value(cells), 'y')
        cells['y']['cost_per_pass'] = 1.31
        self.assertEqual(harness.best_value(cells), 'x')


if __name__ == '__main__':
    unittest.main()
