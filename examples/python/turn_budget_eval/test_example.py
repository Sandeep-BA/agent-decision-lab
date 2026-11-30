"""Offline tests for the turn-budget evaluation. Author: Sandeep Belgavi."""
import json, unittest
from pathlib import Path
import example as ex


class TurnBudgetTest(unittest.TestCase):
    def setUp(self):
        self.r = ex.report()
        self.rows = {row['T']: row for row in self.r['rows']}

    def test_budgets_include_fractions_and_the_production_limit(self):
        self.assertEqual(sorted(self.rows), [5, 6, 10, 15, 20])
        self.assertTrue(self.rows[6]['production'])

    def test_generous_budget_favours_the_variant_that_recovers(self):
        g = self.rows[20]
        self.assertGreater(g['recovers@K1'], g['steady@K1'])
        self.assertLess(g['sign_test_p'], 0.01)

    def test_order_flips_at_the_production_limit_but_is_not_significant(self):
        p = self.rows[6]
        self.assertEqual(p['winner_K1'], 'steady')
        self.assertGreater(p['sign_test_p'], 0.05)

    def test_pass_at_t_is_monotone_in_t_and_k(self):
        tl = ex.tasks()
        runs = ex.sample_runs(tl, 'recovers', 8)
        prev = -1
        for t in range(1, 21):
            v = ex.pass_at(runs, 1, t)
            self.assertGreaterEqual(v, prev)
            self.assertGreaterEqual(ex.pass_at(runs, 8, t), v)
            prev = v

    def test_sign_test_and_wilson(self):
        self.assertEqual(ex.sign_test_p(0, 0), 1.0)
        self.assertEqual(ex.sign_test_p(5, 5), 1.0)
        self.assertEqual(ex.sign_test_p(0, 6), 0.0312)
        lo, hi = ex.wilson(0.5, 100)
        self.assertEqual((lo, hi), (0.404, 0.596))

    def test_expected_json_is_current(self):
        exp = json.loads((Path(__file__).resolve().parent / 'expected.json').read_text(encoding='utf-8'))
        self.assertEqual(json.loads(json.dumps(self.r)), exp)


if __name__ == '__main__':
    unittest.main()
