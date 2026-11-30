"""Tests for the guard rejection monitor. Author: Sandeep Belgavi."""
import json, subprocess, sys, unittest
from pathlib import Path
from monitor import simulate, p_chart, signals, compare_versions, RULES

HERE = Path(__file__).resolve().parent


class MonitorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = simulate()
        cls.ch = p_chart(cls.d, range(1, 15))

    def test_example_output_matches_expected(self):
        out = subprocess.run([sys.executable, 'example.py'], cwd=HERE, capture_output=True, text=True, check=True).stdout
        self.assertEqual(json.loads(out), json.loads((HERE / 'expected.json').read_text(encoding='utf-8')))

    def test_changed_rule_signals_on_the_first_day(self):
        self.assertEqual(signals(self.ch, 15)['refund_over_limit'][0], (15, 'high'))

    def test_overall_rate_hides_the_change(self):
        self.assertEqual(signals(self.ch)['ALL'], [])

    def test_no_signal_in_the_baseline_period(self):
        for rule, sig in signals(self.ch).items():
            self.assertFalse([d for d, _ in sig if d < 15], rule)

    def test_pooled_version_comparison_finds_both_moves(self):
        z = compare_versions(self.d, 'model-a', 'model-b')
        self.assertGreater(z['refund_over_limit']['z'], 3)
        self.assertLess(z['missing_order_id']['z'], -3)
        self.assertLess(abs(z['unknown_isbn']['z']), 2)

    def test_limits_widen_for_small_days(self):
        small = p_chart(simulate(small_days=(16,)), range(1, 15))['refund_over_limit']['points']
        self.assertGreater(small[15]['ucl'] - small[15]['lcl'], 2 * (small[18]['ucl'] - small[18]['lcl']))

    def test_counts_are_consistent(self):
        for rule in RULES:
            self.assertEqual(sum(p['n'] for p in self.ch[rule]['points']), 28 * 400)


if __name__ == '__main__':
    unittest.main()
