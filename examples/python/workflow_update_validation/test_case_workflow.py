"""Tests for the case workflow. Author: Sandeep Belgavi.

The validator tests run offline. The end-to-end test starts Temporal's local dev server and runs
only when RUN_TEMPORAL=1, because the SDK downloads the Temporal CLI on first use.
"""
import asyncio
import json
import os
import unittest
from pathlib import Path

from case_workflow import CaseWorkflow, Correction


class ValidatorTests(unittest.TestCase):
    def setUp(self):
        self.wf = CaseWorkflow()

    def test_unknown_field_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "unknown field refund_reson"):
            self.wf.validate_correct(Correction("refund_reson", "late", 0))

    def test_stale_revision_is_rejected(self):
        self.wf.revision = 1
        with self.assertRaisesRegex(ValueError, "stale: based on revision 0, case is at 1"):
            self.wf.validate_correct(Correction("refund_reason", "late", 0))

    def test_closed_case_is_rejected(self):
        self.wf.closed = True
        with self.assertRaisesRegex(ValueError, "case is closed"):
            self.wf.validate_correct(Correction("refund_reason", "late", 0))

    def test_valid_correction_passes_and_applies(self):
        c = Correction("refund_reason", "late", 0)
        self.assertIsNone(self.wf.validate_correct(c))
        self.assertEqual(self.wf.correct(c), 1)
        self.assertEqual(self.wf.fields["refund_reason"], "late")

    def test_signal_with_typo_changes_nothing(self):
        self.wf.correct_signal(Correction("refund_reson", "late", 0))
        self.assertEqual((self.wf.revision, self.wf.log), (0, ["signal ignored: refund_reson at rev 0"]))


@unittest.skipUnless(os.environ.get("RUN_TEMPORAL") == "1", "set RUN_TEMPORAL=1 to start the local Temporal dev server")
class EndToEndTest(unittest.TestCase):
    def test_matches_recording(self):
        import run_corrections
        expected = json.loads(Path(__file__).with_name("recorded_run.json").read_text(encoding="utf-8"))
        self.assertEqual(json.loads(json.dumps(asyncio.run(run_corrections.scenario()))), expected)


if __name__ == "__main__":
    unittest.main()
