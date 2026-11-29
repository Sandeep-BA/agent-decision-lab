"""Author: Sandeep Belgavi. Tests for the reduction-order example (numpy 2.4.4, CPU)."""
import json
import unittest
from pathlib import Path

import numpy as np

from example import greedy_flips, logit_spread, split_sum


class ReductionOrderTest(unittest.TestCase):
    def test_float32_addition_is_not_associative(self):
        a, b, c = np.float32(1e8), np.float32(-1e8), np.float32(1.0)
        self.assertEqual((a + b) + c, np.float32(1.0))
        self.assertEqual(a + (b + c), np.float32(0.0))

    def test_split_sum_rejects_bad_shapes(self):
        with self.assertRaises(ValueError):
            split_sum(np.ones(10, dtype=np.float32), 3)
        with self.assertRaises(ValueError):
            split_sum(np.ones(8, dtype=np.float64), 2)

    def test_each_split_count_gives_its_own_logit(self):
        s = logit_spread()
        self.assertEqual(s['distinct_float32_values'], 7)
        self.assertLess(s['max_abs_difference'], 2e-6)
        self.assertGreater(s['max_abs_difference'], 1e-6)

    def test_same_order_is_bit_identical(self):
        x = (np.random.default_rng(3).standard_normal(4096)).astype(np.float32)
        self.assertEqual(split_sum(x, 8), split_sum(x.copy(), 8))

    def test_flips_shrink_as_margins_grow(self):
        counts = [greedy_flips(prompts=500, margin_scale=s)['flips'] for s in (1e-8, 1e-6, 1e-5)]
        self.assertGreater(counts[0], counts[1])
        self.assertEqual(counts[2], 0)

    def test_recorded_report(self):
        expected = json.loads(Path(__file__).with_name('expected.json').read_text(encoding='utf-8'))
        flips = {k: v['flips'] for k, v in expected['flips_by_margin_scale'].items()}
        self.assertEqual(flips, {'1e-08': 634, '1e-07': 111, '1e-06': 10, '1e-05': 0})
        self.assertEqual(greedy_flips(margin_scale=1e-6)['flips'], 10)


if __name__ == '__main__':
    unittest.main()
