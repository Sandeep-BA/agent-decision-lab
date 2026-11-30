"""Tests for clustered eval intervals. Author: Sandeep Belgavi."""
import json, random, subprocess, sys, unittest
from pathlib import Path
import clustered as c

HERE = Path(__file__).resolve().parent


class ClusteredTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        out = subprocess.run([sys.executable, 'example.py'], cwd=HERE, capture_output=True, text=True, check=True).stdout
        cls.out = json.loads(out)

    def test_example_output_matches_expected(self):
        self.assertEqual(self.out, json.loads((HERE / 'expected.json').read_text(encoding='utf-8')))

    def test_naive_interval_undercovers_with_correlated_variants(self):
        cov = self.out['coverage_40x10_icc_0.2']
        self.assertLess(cov['naive']['coverage'], 0.85)
        self.assertGreater(cov['cluster_robust']['coverage'], 0.92)

    def test_all_intervals_agree_when_rows_are_independent(self):
        cov = self.out['coverage_400x1_independent']
        for k, v in cov.items():
            self.assertGreater(v['coverage'], 0.93, k)

    def test_t_critical_value_helps_with_ten_clusters(self):
        cov = self.out['coverage_10x40_icc_0.2']
        self.assertGreater(cov['cluster_robust_t']['coverage'], cov['cluster_robust']['coverage'])

    def test_design_effect(self):
        self.assertAlmostEqual(c.design_effect(10, 0.2), 2.8)
        self.assertEqual(c.design_effect(1, 0.9), 1)

    def test_icc_is_near_one_for_identical_variants_and_near_zero_for_independent_rows(self):
        rng = random.Random(5)
        same = [[x] * 5 for x in (rng.random() < 0.6 for _ in range(200))]
        self.assertGreater(c.icc(same), 0.99)
        indep = [[1 if rng.random() < 0.6 else 0 for _ in range(5)] for _ in range(400)]
        self.assertLess(abs(c.icc(indep)), 0.05)


if __name__ == '__main__':
    unittest.main()
