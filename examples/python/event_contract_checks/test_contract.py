"""Tests: registry verdicts per change and what the semantic checks add. Author: Sandeep Belgavi."""
import unittest

from contract import KINDS, V1, change, compatible, semantic_problems

EXPECTED = {  # change: (BACKWARD ok, FORWARD ok)
    "add_optional": (True, True), "add_required": (False, True), "remove_optional": (True, True),
    "remove_required": (True, False), "rename": (False, False), "unit_change": (True, True), "enum_add": (True, False),
}


class ContractTests(unittest.TestCase):
    def test_registry_matrix(self):
        for k in KINDS:
            v2, _ = change(k)
            b, f = EXPECTED[k]
            self.assertEqual(not compatible(v2, V1, "BACKWARD"), b, k)
            self.assertEqual(not compatible(v2, V1, "FORWARD"), f, k)
            self.assertEqual(not compatible(v2, V1, "FULL"), b and f, k)
            self.assertEqual(compatible(v2, V1, "NONE"), [], k)

    def test_unit_change_passes_every_mode_but_fails_semantics(self):
        v2, sample = change("unit_change")
        for m in ["BACKWARD", "FORWARD", "FULL"]:
            self.assertEqual(compatible(v2, V1, m), [])
        self.assertEqual(semantic_problems(sample, 600), ["amount 45000 is outside 1..600 INR (the order total)"])

    def test_semantics_catch_what_backward_allows(self):
        for k in ["remove_required", "enum_add"]:
            v2, sample = change(k)
            self.assertEqual(compatible(v2, V1, "BACKWARD"), [])
            self.assertTrue(semantic_problems(sample, 600), k)

    def test_safe_change_passes_everything(self):
        v2, sample = change("add_optional")
        self.assertEqual(compatible(v2, V1, "FULL"), [])
        self.assertEqual(semantic_problems(sample, 600), [])

    def test_enum_default_makes_old_reader_tolerant(self):
        old = {"fields": {"reason_code": {"type": "enum", "symbols": ["damaged"], "default": "damaged"}}}
        new = {"fields": {"reason_code": {"type": "enum", "symbols": ["damaged", "damaged_in_transit"]}}}
        self.assertEqual(compatible(new, old, "FORWARD"), [])


if __name__ == "__main__":
    unittest.main()
