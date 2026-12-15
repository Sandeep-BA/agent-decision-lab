"""Tests for the set -e cases. Author: Sandeep Belgavi. Skipped when bash is not on PATH."""
import json
import unittest
from pathlib import Path

import errexit_cases as e

RECORDED = json.loads(Path(__file__).with_name("recorded_run.json").read_text(encoding="utf-8"))


@unittest.skipIf(e.bash() is None, "bash not on PATH")
class ErrexitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = e.run_all()["cases"]

    def test_exit_status_and_continuation_match_the_recording(self):
        for name, rec in RECORDED["cases"].items():
            with self.subTest(name):
                self.assertEqual((self.res[name]["exit"], self.res[name]["continued"]), (rec["exit"], rec["continued"]))

    def test_function_in_condition_ignores_set_e(self):
        self.assertEqual(self.res["function_called_in_if"]["output"], ["after-false", "f-ok", "reached"])

    def test_local_masks_the_substitution_status(self):
        self.assertEqual(self.res["local_with_assignment"]["exit"], 0)
        self.assertEqual(self.res["local_then_assignment"]["exit"], 1)

    def test_post_increment_from_zero_stops_the_script(self):
        self.assertEqual((self.res["post_increment_from_zero"]["exit"], self.res["post_increment_from_zero"]["output"]), (1, []))

    def test_strict_header_reports_and_stops(self):
        r = self.res["strict_header"]
        self.assertEqual(r["exit"], 1)
        self.assertIn("n=1", r["output"])
        self.assertTrue(any(l.startswith("failed at line ") and l.endswith(": false") for l in r["output"]))
        self.assertNotIn("should not print", r["output"])


if __name__ == "__main__":
    unittest.main()
