"""Expected outcomes for this example. Author: Sandeep Belgavi."""
import json
import unittest

import example


class TryConfirmCancel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = example.main()

    def test_matches_recorded_output(self):
        with open('expected.json', encoding='utf-8') as f:
            self.assertEqual(json.loads(json.dumps(self.r)), json.load(f))

    def test_both_participants_agree_on_the_easy_paths(self):
        for name in ('happy_path', 'payment_refused_then_cancel'):
            self.assertEqual(self.r[name]['naive'], self.r[name]['robust'])

    def test_cancel_before_try_leaves_a_hanging_hold_without_a_tombstone(self):
        s = self.r['cancel_arrives_before_try']
        self.assertEqual(s['naive']['holds_open_after_coordinator_finished']['stock'], 1)
        self.assertEqual(s['robust']['holds_open_after_coordinator_finished']['stock'], 0)
        self.assertIn('t=8 stock: TX-3 try refused: cancel already seen', s['robust_log'])

    def test_retried_try_must_not_hold_twice(self):
        s = self.r['retried_try']
        self.assertEqual((s['naive']['stock_available'], s['robust']['stock_available']), (1, 2))

    def test_confirm_on_an_expired_hold_oversells(self):
        s = self.r['confirm_after_hold_expired']
        self.assertEqual((s['naive']['oversold'], s['robust']['oversold']), (1, 0))
        self.assertEqual(s['robust']['confirmed']['stock'], ['TX-6'])
        self.assertIn('t=90 payment: TX-5 confirm refused: hold expired', s['robust_log'])


if __name__ == '__main__':
    unittest.main()
