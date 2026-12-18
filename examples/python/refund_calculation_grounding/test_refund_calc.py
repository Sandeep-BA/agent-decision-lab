"""Tests for refund_calc.py. Author: Sandeep Belgavi."""
import unittest

import refund_calc as rc


class RefundCalcTest(unittest.TestCase):
    def total(self, *policy):
        return rc.calculate(rc.ORDER, rc.RETURNS, *policy)['refund.total']

    def test_policies_give_different_totals(self):
        self.assertEqual(self.total('half_up', 'per_line', 'exact'), 2053)
        self.assertEqual(self.total('half_even', 'per_line', 'exact'), 2053)
        self.assertEqual(self.total('half_up', 'on_total', 'exact'), 2052)
        self.assertEqual(self.total('half_up', 'per_line', 'float'), 2051)

    def test_float_misses_the_exact_tie(self):
        # 1335 + 895 = 2230 cents at 85 percent is exactly 1895.5 cents; binary floating point lands just below it.
        self.assertEqual(rc.div_round(2230 * 8500, 10000, 'half_up'), 1896)
        items = 13.35 * (1 - 1500 / 10000) + 8.95 * (1 - 1500 / 10000)   # the calculator's float steps
        self.assertEqual(repr(items * 100), '1895.4999999999998')

    def test_div_round_modes(self):
        self.assertEqual(rc.div_round(5, 2, 'half_up'), 3)
        self.assertEqual(rc.div_round(5, 2, 'half_even'), 2)
        self.assertEqual(rc.div_round(7, 2, 'half_even'), 4)
        self.assertEqual(rc.div_round(-5, 2, 'half_up'), -3)

    def test_grounding_verdicts(self):
        figs = rc.calculate(rc.ORDER, rc.RETURNS)
        d = rc.drafts(figs)
        self.assertEqual(rc.grounding_check(d['grounded'], figs)['verdict'], 'send')
        self.assertEqual(rc.grounding_check(d['model_math'], figs)['unknown'], ['$20.54'])
        self.assertEqual(rc.grounding_check(d['forgot_coupon'], figs)['verdict'], 'block_unknown_amount')
        self.assertEqual(rc.grounding_check(d['no_amount'], figs)['verdict'], 'block_missing_total')

    def test_amount_from_another_policy_is_blocked(self):
        figs = rc.calculate(rc.ORDER, rc.RETURNS)
        self.assertEqual(rc.grounding_check('Refund: $20.52.', figs)['verdict'], 'block_unknown_amount')

    def test_invalid_returns_rejected(self):
        with self.assertRaises(ValueError):
            rc.calculate(rc.ORDER, {'BK-POEMS': 4})
        with self.assertRaises(ValueError):
            rc.calculate(rc.ORDER, {'BK-MISSING': 1})
        with self.assertRaises(ValueError):
            rc.calculate(rc.ORDER, rc.RETURNS, 'half_down')


if __name__ == '__main__':
    unittest.main()
