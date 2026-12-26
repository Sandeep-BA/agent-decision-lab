"""Tests for the unknown-status companion. Author: Sandeep Belgavi."""
import json
import unittest
from pathlib import Path

import contract as c


class ContractTest(unittest.TestCase):
    def test_strict_list_hides_every_case(self):
        r = c.simulate("strict_list")
        self.assertEqual((r["visible"], r["noted"], r["overwritten"]), (0, 0, 0))
        self.assertTrue(r["bad"])

    def test_dropped_rows_are_hidden(self):
        self.assertEqual(c.simulate("drop_row")["hidden"], 2)

    def test_default_is_written_back_only_by_a_full_object_write(self):
        self.assertEqual(c.simulate("coerce_default", "full_object")["overwritten"], 2)
        partial = c.simulate("coerce_default", "changed_fields")
        self.assertEqual((partial["overwritten"], partial["wrong_notes"]), (0, 2))

    def test_preserved_value_is_escalated_and_untouched(self):
        for write in c.WRITES:
            r = c.simulate("preserve_raw", write)
            self.assertEqual((r["visible"], r["escalated"], r["overwritten"], r["bad"]), (6, 2, 0, False))

    def test_updated_reader_or_no_new_status_makes_policies_equal(self):
        for p in c.POLICIES:
            self.assertFalse(c.simulate(p, known="yes")["bad"])
            self.assertFalse(c.simulate(p, new_cases=0)["bad"])

    def test_invalid_settings_are_refused(self):
        with self.assertRaises(ValueError):
            c.simulate("ignore")
        with self.assertRaises(ValueError):
            c.simulate(new_cases=3)

    def test_vectors_are_current(self):
        self.assertEqual(json.loads(Path(__file__).with_name("vectors.json").read_text()), json.loads(json.dumps(c.vectors())))

    def test_pydantic_behaviour(self):
        try:
            import pydantic_probe
        except ImportError:
            self.skipTest("pydantic is not installed")
        out = pydantic_probe.main()
        self.assertEqual(out["strict_list"]["rows_returned"], 0)
        self.assertEqual(out["strict_list"]["loc"], [1, "status"])
        self.assertEqual(out["tolerant_list"][1]["status"], {"kind": "unknown", "raw": "awaiting_supplier"})
        self.assertEqual(out["tolerant_list"][0]["status"], "open")


if __name__ == "__main__":
    unittest.main()
