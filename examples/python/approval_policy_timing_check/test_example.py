"""Tests for the timing distinguishability check. Author: Sandeep Belgavi."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

import distinguish

HERE = Path(__file__).resolve().parent


class DistinguishTests(unittest.TestCase):
    def test_no_effect_is_near_chance(self):
        acc = distinguish.balanced_accuracy(distinguish.synthetic(400, 0.0, 2.0, seed=3))
        self.assertLess(abs(acc - 0.5), 0.08)

    def test_large_effect_is_separable(self):
        self.assertGreater(distinguish.balanced_accuracy(distinguish.synthetic(200, 6.0, 2.0, seed=3)), 0.9)

    def test_needs_two_settings(self):
        with self.assertRaises(AssertionError):
            distinguish.balanced_accuracy([('a', 1.0), ('a', 2.0)])

    def test_example_prints_expected(self):
        out = subprocess.run([sys.executable, 'example.py'], cwd=HERE, capture_output=True, text=True, check=True).stdout
        self.assertEqual(json.loads(out), json.loads((HERE / 'expected.json').read_text(encoding='utf-8')))


if __name__ == '__main__':
    unittest.main()
