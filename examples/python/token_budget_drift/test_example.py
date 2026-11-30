"""Offline tests for the token budget drift example. Author: Sandeep Belgavi."""
import json, unittest
from pathlib import Path

import example as ex

HERE = Path(__file__).resolve().parent


class TokenBudgetDriftTest(unittest.TestCase):
    def setUp(self):
        self.rec = json.loads((HERE / 'recorded_counts.json').read_text(encoding='utf-8'))
        self.rows = {r['id']: r for r in ex.drift_table(self.rec)}

    def test_recording_covers_every_fixture_and_encoding(self):
        ids = {s['id'] for s in ex.load_samples()}
        self.assertEqual(ids, {r['id'] for r in self.rec['rows']})
        for r in self.rec['rows']:
            self.assertEqual(set(r['tokens']), set(ex.ENCODINGS))
            self.assertGreater(r['tokens'][ex.TARGET], 0)

    def test_chars_over_four_is_close_only_for_english_prose_and_code(self):
        self.assertLess(abs(self.rows['english_reply']['estimate_error_pct']), 10)
        self.assertLess(abs(self.rows['python_code']['estimate_error_pct']), 10)
        for sid in ('identifiers', 'base64_attachment', 'json_order', 'kannada_reply', 'markdown_table'):
            self.assertLess(self.rows[sid]['estimate_error_pct'], -25, sid)

    def test_older_encodings_count_indic_text_several_times_higher(self):
        self.assertGreater(self.rows['kannada_reply']['cl100k_vs_target_pct'], 300)
        self.assertGreater(self.rows['hindi_reply']['cl100k_vs_target_pct'], 150)
        self.assertLess(abs(self.rows['identifiers']['cl100k_vs_target_pct']), 2)

    def test_margin_decides_the_kannada_case_and_estimate_is_wrong_for_json(self):
        a = ex.budget_case(self.rec, 'kannada_reply', 64, 8192, 1024, 0.0)
        b = ex.budget_case(self.rec, 'kannada_reply', 64, 8192, 1024, 0.10)
        c = ex.budget_case(self.rec, 'json_order', 60, 8192, 1024, 0.10)
        self.assertEqual((a['estimate_says_fits'], a['actually_fits']), (True, True))
        self.assertEqual((b['estimate_says_fits'], b['actually_fits']), (True, False))
        self.assertEqual((c['estimate_says_fits'], c['actually_fits']), (True, False))

    def test_fits_guard_edges(self):
        self.assertTrue(ex.fits(7168, 1024, 8192, 0.0))
        self.assertFalse(ex.fits(7169, 1024, 8192, 0.0))
        with self.assertRaises(ValueError):
            ex.fits(1, 1, 10, 1.0)

    def test_expected_json_matches_current_output(self):
        exp = json.loads((HERE / 'expected.json').read_text(encoding='utf-8'))
        self.assertEqual(exp['drift'], ex.drift_table(self.rec))


if __name__ == '__main__':
    unittest.main()
