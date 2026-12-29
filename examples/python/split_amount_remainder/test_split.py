"""Tests for the split companion. Author: Sandeep Belgavi."""
import json
import unittest
from pathlib import Path

import split as s


class SplitTest(unittest.TestCase):
    def test_rounding_each_line_loses_a_unit(self):
        self.assertEqual(s.split(100, [1, 1, 1], "round_each"), [33, 33, 33])
        self.assertEqual(s.split(2, [1, 1, 1, 1], "round_last"), [1, 1, 1, -1])

    def test_largest_remainder_and_cumulative_over_the_grid(self):
        for amount, weights in s.grid():
            for method in ("largest_remainder", "cumulative"):
                j = s.judge(amount, weights, method)
                self.assertTrue(j["sum_ok"] and j["within_one"] and not j["negative"], (amount, weights, method))

    def test_a_larger_amount_can_shrink_a_part(self):
        self.assertEqual((s.split(3, [1, 3, 3]), s.split(4, [1, 3, 3])), ([1, 1, 1], [0, 2, 2]))
        self.assertEqual(s.shrinking_parts(), {"largest_remainder": (123, 7375), "cumulative": (1039, 7375)})

    def test_reversals(self):
        self.assertEqual(sum(s.reverse(50, 4, "per_unit")), 52)
        for share in range(0, 200):
            for units in range(1, 12):
                back = s.reverse(share, units)
                self.assertEqual(sum(back), share)
                self.assertGreaterEqual(min(back), 0)

    def test_grid_counts_and_vectors(self):
        rows = list(s.grid())
        self.assertEqual((len(rows), sum(not s.judge(a, w, "round_each")["sum_ok"] for a, w in rows)), (45000, 21812))
        self.assertEqual(json.loads((Path(__file__).parent / "vectors.json").read_text(encoding="utf-8")), s.vectors())

    def test_invalid_input(self):
        for bad in ((-1, [1], "cumulative"), (1, [], "cumulative"), (1, [0, 0], "cumulative"), (1, [1, -1], "cumulative"), (1, [1], "x")):
            self.assertRaises(ValueError, s.split, *bad)
        self.assertRaises(ValueError, s.reverse, 1, 0)


if __name__ == "__main__":
    unittest.main()
