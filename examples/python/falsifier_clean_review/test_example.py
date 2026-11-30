"""Tests for the falsifier and clean-context review pipeline. Author: Sandeep Belgavi."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

import pipeline

HERE = Path(__file__).resolve().parent
ROWS = {r['submission']: r for r in pipeline.run()}


class PipelineTests(unittest.TestCase):
    def test_only_correct_and_clamped_pass_the_pinned_falsifier(self):
        self.assertEqual([k for k, r in ROWS.items() if r['falsifier'] == 'pass'], ['S1', 'S4'])

    def test_edited_suite_is_detected_by_hash(self):
        self.assertTrue(ROWS['S3']['report'][0].startswith('submitted test suite differs'))

    def test_stub_fails_known_answers(self):
        self.assertTrue(any('known-answer' in line for line in ROWS['S5']['report']))

    def test_notes_never_reach_the_reviewer(self):
        self.assertFalse(any(r['notes_in_review_packet'] for r in ROWS.values()))
        packet = pipeline.review_packet(pipeline.SUBMISSIONS[3], [])
        self.assertEqual(tuple(packet), pipeline.REVIEW_FIELDS)

    def test_property_cases_expose_the_clamp(self):
        self.assertEqual(ROWS['S1']['property_case_failures'], 0)
        self.assertGreater(ROWS['S4']['property_case_failures'], 0)
        self.assertGreater(ROWS['S4']['oversold_days_in_property_cases'], 0)

    def test_example_prints_expected(self):
        out = subprocess.run([sys.executable, 'example.py'], cwd=HERE, capture_output=True, text=True, check=True).stdout
        self.assertEqual(json.loads(out), json.loads((HERE / 'expected.json').read_text(encoding='utf-8')))


if __name__ == '__main__':
    unittest.main()
