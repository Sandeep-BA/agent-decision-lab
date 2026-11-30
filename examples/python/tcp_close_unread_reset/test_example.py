"""Tests for the TCP close probe. Author: Sandeep Belgavi. Outcomes recorded on Windows 11; the
platform-independent claims (lingering close and full reads deliver the response) are asserted on
every system, the reset outcomes only where they were recorded."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

import probe

HERE = Path(__file__).resolve().parent
BIG = 4_000_000


class CloseTests(unittest.TestCase):
    def test_reading_everything_delivers_the_response(self):
        self.assertEqual(probe.summary('read_all_then_close', BIG, trials=5)['response_read'], 5)

    def test_lingering_close_delivers_the_response(self):
        r = probe.summary('lingering_close', BIG, trials=5)
        self.assertEqual((r['response_read'], r['reset_on_read']), (5, 0))

    def test_no_unread_bytes_means_no_reset(self):
        self.assertEqual(probe.summary('close_with_unread', 0, trials=5)['reset_on_read'], 0)

    @unittest.skipUnless(sys.platform == 'win32', 'reset outcomes were recorded on Windows 11')
    def test_close_with_unread_bytes_resets_and_loses_the_response(self):
        r = probe.summary('close_with_unread', BIG, trials=5)
        self.assertEqual(r['response_read'], 0)
        self.assertGreaterEqual(r['reset_on_read'], 4)

    @unittest.skipUnless(sys.platform == 'win32', 'reset outcomes were recorded on Windows 11')
    def test_linger_zero_resets_even_without_a_body(self):
        r = probe.summary('linger_zero', 0, trials=5)
        self.assertEqual(r['response_read'], 0)
        self.assertGreaterEqual(r['reset_on_read'], 4)

    @unittest.skipUnless(sys.platform == 'win32', 'expected.json is the Windows 11 recording')
    def test_example_prints_expected(self):
        out = subprocess.run([sys.executable, 'example.py'], cwd=HERE, capture_output=True, text=True, check=True, timeout=300).stdout
        self.assertEqual(json.loads(out), json.loads((HERE / 'expected.json').read_text(encoding='utf-8')))


if __name__ == '__main__':
    unittest.main()
