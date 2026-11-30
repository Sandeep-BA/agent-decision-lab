"""Tests for the span masking example. Author: Sandeep Belgavi."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

import masking

HERE = Path(__file__).resolve().parent


class MaskingTests(unittest.TestCase):
    def setUp(self):
        self.r = masking.run()

    def test_repr_hides_the_secrets(self):
        self.assertFalse(self.r['repr_shows_secret'])

    def test_naive_serializer_exports_all_three_and_the_dict_token(self):
        self.assertEqual(len(self.r['naive_leaks']), 4)
        self.assertEqual({x[2] for x in self.r['naive_leaks']}, {'access_token', 'refresh_token', 'client_secret'})

    def test_masked_serializer_exports_none(self):
        self.assertEqual(self.r['masked_leaks'], [])
        self.assertTrue(self.r['ordinary_token_key_kept'])

    def test_scanner_finds_stored_secrets_only_in_the_naive_export(self):
        self.assertEqual(len(self.r['scan_of_naive_export']), 4)
        self.assertEqual(self.r['scan_of_masked_export'], [])

    def test_example_prints_expected(self):
        out = subprocess.run([sys.executable, 'example.py'], cwd=HERE, capture_output=True, text=True, check=True).stdout
        self.assertEqual(json.loads(out), json.loads((HERE / 'expected.json').read_text(encoding='utf-8')))


if __name__ == '__main__':
    unittest.main()
