"""Bucket functions stay in range; the legacy fix moves nothing else. Author: Sandeep Belgavi."""
import unittest
from buckets import MIN_INT, floor_mod, java_string_hash, legacy, legacy_fixed, mask
from demo import RESULT

MIN_KEYS = ["polygenelubricants", "GydZG_", "DESIGNING WORKHOUSES"]


class BucketTests(unittest.TestCase):
    def test_port_matches_jdk(self):
        self.assertEqual(RESULT["CASE-1001"]["hash"], -854971171)
        self.assertEqual((RESULT["CASE-1001"]["legacy16"], RESULT["CASE-1001"]["floormod16"]), (3, 13))
        for k in MIN_KEYS:
            self.assertEqual(java_string_hash(k), MIN_INT)
            self.assertEqual(RESULT[k]["legacy16"], 0)
            self.assertEqual(RESULT[k]["legacy10"], -8)
            self.assertEqual(RESULT[k]["floormod10"], 2)

    def test_safe_functions_in_range(self):
        for n in (10, 12, 16, 7):
            for k in MIN_KEYS + ["CASE-1001", "CASE-1002", "Jenya", "Tanishka"]:
                for f in (floor_mod, mask, legacy_fixed):
                    self.assertTrue(0 <= f(k, n) < n, (f.__name__, k, n))

    def test_legacy_fix_moves_only_min_value(self):
        keys = [f"CASE-{i}" for i in range(1000, 3000)]
        moved = [k for k in keys if legacy(k, 10) != legacy_fixed(k, 10)]
        self.assertTrue(all(java_string_hash(k) == MIN_INT for k in moved))

    def test_switching_formula_moves_negative_hashes(self):
        keys = [f"CASE-{i}" for i in range(1000, 3000)]
        for n, expected in ((10, 1600), (16, 1752)):
            moved = sum(1 for k in keys if legacy(k, n) != floor_mod(k, n))
            # A negative hash keeps its bucket only when |h| mod n is 0 or exactly n/2.
            predicted = sum(1 for k in keys if java_string_hash(k) < 0
                            and abs(java_string_hash(k)) % n not in (0, n / 2))
            self.assertEqual(moved, predicted)
            self.assertEqual(moved, expected)   # every one of these 2,000 ids hashes negative


if __name__ == "__main__":
    unittest.main()
