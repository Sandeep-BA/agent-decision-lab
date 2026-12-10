"""Tests for the advisory-shape finder and the recorded probe output. Author: Sandeep Belgavi."""
import re
import unittest
from pathlib import Path

from find_shape import scan, shape

HERE = Path(__file__).parent


class ShapeTests(unittest.TestCase):
    def test_reference_normalisation(self):
        self.assertEqual(shape("roles[u].granted"), shape("roles.alice.granted"))
        self.assertNotEqual(shape("roles[u].granted"), shape("roles[u].denied"))

    def test_sample_policy_is_flagged(self):
        hits = scan((HERE / "policies" / "orders.rego").read_text(encoding="utf-8"))
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["ref_shape"], "roles.*.granted")

    def test_unrelated_policy_is_not_flagged(self):
        self.assertEqual(scan((HERE / "policies" / "refunds.rego").read_text(encoding="utf-8")), [])

    def test_contains_alone_is_not_flagged(self):
        self.assertEqual(scan('package p\nroles.alice.granted contains "admin" if input.x\n'), [])

    def test_recorded_probe_shows_flip_only_on_1_23_1(self):
        out = (HERE / "probe_output.txt").read_text(encoding="utf-8")
        v1231, v1232 = out.split("== OPA 1.23.2")
        self.assertRegex(v1231, r"5 refunds\.allow for roles \[viewer\]: \{\"result\":true\}")
        self.assertRegex(v1232, r"5 refunds\.allow for roles \[viewer\]: \{\"result\":false\}")
        self.assertIn('"geetha":{"granted":["admin"]}', v1231)
        self.assertIn('"geetha":{"granted":[]}', v1232)


if __name__ == "__main__":
    unittest.main()
