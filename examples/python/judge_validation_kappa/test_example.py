"""Tests for judge validation. Author: Sandeep Belgavi."""
import json, unittest
from pathlib import Path
import example, validate as v


class JudgeValidationTests(unittest.TestCase):
    def setUp(self):
        self.out = example.main()

    def test_agreement_hides_missed_failures(self):
        lenient = self.out['lenient_judge']
        self.assertEqual(lenient['agreement'], 0.94)
        self.assertEqual(lenient['fail_recall'], 0.35)
        self.assertFalse(lenient['decision']['replace_review'])
        self.assertEqual((self.out['always_pass']['agreement'], self.out['always_pass']['kappa']), (0.92, 0.0))

    def test_careful_judge_still_needs_more_failures(self):
        c = self.out['careful_judge']
        self.assertEqual(c['fail_recall'], 0.85)
        self.assertLess(c['fail_recall_95ci'][0], 0.8, '40 failures cannot show recall is at least 0.8')

    def test_kappa_formula(self):
        r = v.report({'tp': 20, 'fn': 5, 'fp': 10, 'tn': 15})
        self.assertAlmostEqual(r['kappa'], 0.4, places=3)

    def test_wilson_bounds(self):
        lo, hi = v.wilson(0, 40)
        self.assertEqual(lo, 0.0)
        self.assertAlmostEqual(hi, 0.0876, places=3)

    def test_sample_size(self):
        self.assertEqual(self.out['sample_size']['failures_for_pm_0.10'], 49)
        self.assertEqual(self.out['sample_size']['random_cases_at_8pct'], 613)

    def test_enriched_precision_must_be_reweighted(self):
        e = self.out['enriched_sample']
        self.assertGreater(e['naive_precision_in_enriched_sample'], 0.95)
        self.assertLess(e['precision_at_8pct'], 0.7)

    def test_matches_expected(self):
        self.assertEqual(json.loads(json.dumps(self.out)), json.loads(Path(__file__).with_name('expected.json').read_text(encoding='utf-8')))


if __name__ == '__main__':
    unittest.main()
