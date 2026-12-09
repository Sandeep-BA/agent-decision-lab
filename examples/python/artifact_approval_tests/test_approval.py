"""Tests for the approval-test example. Author: Sandeep Belgavi."""
import json
import tempfile
import unittest
from pathlib import Path

import approval as a


class Rows(unittest.TestCase):
    def setUp(self):
        self.baseline = a.run(a.RECORDING_V1, a.TEMPLATE_V1, 1)

    def counts(self, r):
        return (r["unchanged"], r["presentation_change"], r["decision_change"])

    def test_no_scrubbers_every_artifact_differs(self):
        r = a.compare(self.baseline, a.run(a.RECORDING_V1, a.TEMPLATE_V1, 2), scrub=False)
        self.assertEqual(self.counts(r), (0, 5, 0))

    def test_scrubbers_make_it_stable(self):
        r = a.compare(self.baseline, a.run(a.RECORDING_V1, a.TEMPLATE_V1, 2), scrub=True)
        self.assertEqual(self.counts(r), (5, 0, 0))

    def test_template_change_is_presentation(self):
        r = a.compare(self.baseline, a.run(a.RECORDING_V1, a.TEMPLATE_V2, 2), scrub=True)
        self.assertEqual(self.counts(r), (0, 5, 0))

    def test_new_recording_reports_one_decision_change(self):
        r = a.compare(self.baseline, a.run(a.RECORDING_V2, a.TEMPLATE_V1, 2), scrub=True)
        self.assertEqual(self.counts(r), (4, 0, 1))
        self.assertEqual(r["decision_changes"], [{"case_id": "CASE-6304", "fields": ["action", "amount"]}])

    def test_amount_change_in_a_recording_is_a_decision_change(self):
        rec = json.loads(json.dumps(a.RECORDING_V1))
        rec["CASE-6302"]["amount"] = 8.99
        r = a.compare(self.baseline, a.run(rec, a.TEMPLATE_V1, 2), scrub=True)
        self.assertEqual(r["decision_changes"], [{"case_id": "CASE-6302", "fields": ["amount"]}])

    def test_renamed_prose_field_is_not_hidden(self):
        email, rec = self.baseline["CASE-6301"]
        renamed = {("note" if k == "agent_note" else k): v for k, v in rec.items()}
        self.assertNotEqual(a.scrub_record(rec), a.scrub_record(renamed))

    def test_file_approval_writes_received_and_never_approves(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            self.assertEqual(len(a.verify(d, self.baseline)), 5, "nothing approved yet")
            for f in d.glob("*.received.txt"):
                f.rename(f.with_name(f.name.replace(".received.", ".approved.")))  # the human review step
            self.assertEqual(a.verify(d, a.run(a.RECORDING_V1, a.TEMPLATE_V1, 3)), [])
            self.assertEqual(a.verify(d, a.run(a.RECORDING_V2, a.TEMPLATE_V1, 3)), ["CASE-6304"])
            self.assertTrue((d / "CASE-6304.received.txt").exists())

    def test_expected_output(self):
        expected = json.loads((Path(__file__).parent / "expected_output.json").read_text())
        self.assertEqual(a.demo(), expected)


if __name__ == "__main__":
    unittest.main()
