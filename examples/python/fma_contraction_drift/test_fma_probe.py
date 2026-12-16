"""Tests for fma_probe and the tolerance helpers. Author: Sandeep Belgavi. Run: python -m unittest -v"""
import json
import math
import unittest
from pathlib import Path

from fma_probe import cases, diff_of_products
from tolerances import close, safe_hypot_diff

HERE = Path(__file__).resolve().parent


class FmaTest(unittest.TestCase):
    def test_same_product_difference(self):
        self.assertEqual(diff_of_products(1 / 3, 3.0, 1 / 3, 3.0, False), 0.0)
        self.assertEqual(diff_of_products(1 / 3, 3.0, 1 / 3, 3.0, True), -5.551115123125783e-17)

    def test_fma_rounds_once(self):
        # 0.1 * 10 - 1 is exactly 0 with two roundings and the product's rounding error with one
        self.assertEqual(0.1 * 10 - 1.0, 0.0)
        self.assertNotEqual(math.fma(0.1, 10.0, -1.0), 0.0)

    def test_recorded_cases(self):
        expected = json.loads((HERE / 'expected_output.json').read_text(encoding='utf-8'))
        self.assertEqual(cases(), expected)

    def test_derived_tolerance_accepts_all_dot_products(self):
        d = cases()['dot64']
        self.assertEqual(d['accepted_by_derived_tolerance'], d['trials'])
        self.assertGreater(d['bitwise_different'], 1000)

    def test_helpers(self):
        self.assertTrue(close(1.0, 1.0 + 1e-15, 64))
        self.assertFalse(close(1.0, 1.0 + 1e-9, 64))
        self.assertEqual(safe_hypot_diff(1.7899567764583166, 1.7899567764583166), 0.0)
        self.assertEqual(safe_hypot_diff(5.0, 3.0), 4.0)


if __name__ == '__main__':
    unittest.main()
