"""Author: Sandeep Belgavi. The same contract suite separates a verified fake from a hand mock."""
import json
import unittest
from pathlib import Path

import example


class VerifiedFakes(unittest.TestCase):
    def test_expected_file(self):
        exp = json.loads((Path(__file__).parent / "expected.json").read_text(encoding="utf-8"))
        self.assertEqual(example.run_contracts(example.VerifiedFake), exp["matrix"]["verified_fake"])
        self.assertEqual(example.run_contracts(example.HandMock), exp["matrix"]["hand_mock"])

    def test_fake_passes_everything_the_v1_sandbox_passes(self):
        self.assertEqual(example.run_contracts(example.VerifiedFake), example.run_contracts(lambda: example.Sandbox(1)))

    def test_hand_mock_passes_only_happy_paths(self):
        passed = [n for n, r in example.run_contracts(example.HandMock).items() if r == "pass"]
        self.assertEqual(len(passed), 4)
        self.assertIn("creates a return", passed)

    def test_workflow_bug_is_visible_only_against_the_fake(self):
        self.assertEqual(example.agent_refund_workflow(example.HandMock(), example.PLAN)[1][0], 201)
        self.assertEqual(example.agent_refund_workflow(example.VerifiedFake(), example.PLAN)[1][0], 409)

    def test_running_the_suite_against_the_new_sandbox_exposes_drift(self):
        fake, v2 = example.run_contracts(example.VerifiedFake), example.run_contracts(lambda: example.Sandbox(2))
        self.assertEqual([n for n in fake if fake[n] != v2[n]], ["accepts a request without a reason code"])


if __name__ == "__main__":
    unittest.main()
