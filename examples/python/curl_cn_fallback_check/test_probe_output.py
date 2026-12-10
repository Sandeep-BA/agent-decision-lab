"""Checks the recorded curl probe output. Author: Sandeep Belgavi."""
import unittest
from pathlib import Path

OUT = (Path(__file__).parent / "probe_output.txt").read_text(encoding="utf-8")


class RecordedProbe(unittest.TestCase):
    def test_cn_only_accepted_by_8_23_and_refused_by_8_24(self):
        self.assertIn("cert=cnonly curl=8.23.0_3 -> ok exit=0", OUT)
        self.assertIn("cert=cnonly curl=8.24.0_1 -> curl: (60) SSL: no alternative certificate subject name matches", OUT)

    def test_san_certificate_accepted_by_both(self):
        self.assertIn("cert=san curl=8.23.0_3 -> ok exit=0", OUT)
        self.assertIn("cert=san curl=8.24.0_1 -> ok exit=0", OUT)

    def test_windows_builds_had_no_ntlm_in_either_release(self):
        self.assertEqual(OUT.count("option --ntlm: the installed libcurl version does not support this"), 2)


if __name__ == "__main__":
    unittest.main()
