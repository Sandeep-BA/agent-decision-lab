"""Tests for the nginx advisory condition mapper. Author: Sandeep Belgavi."""
import unittest
from pathlib import Path

from scan_nginx import assess, version_fixed

HERE = Path(__file__).parent


def hits(name):
    return {r["cve"] for r in assess((HERE / "samples" / name).read_text(encoding="utf-8")) if r["config_meets_condition"]}


class ScanTests(unittest.TestCase):
    def test_store_front_meets_five_conditions(self):
        self.assertEqual(hits("store_front.conf"), {"CVE-2026-137663", "CVE-2026-141128", "CVE-2026-141132",
                                                    "CVE-2026-141133", "CVE-2026-141135"})

    def test_static_site_meets_only_mp4(self):
        self.assertEqual(hits("static_only.conf"), {"CVE-2026-141138"})

    def test_underscores_without_cgi_backend_is_not_flagged(self):
        r = assess("underscores_in_headers on;\nproxy_pass http://app;\n")
        self.assertFalse(next(x for x in r if x["cve"] == "CVE-2026-141132")["config_meets_condition"])

    def test_comments_are_ignored(self):
        r = assess("# mp4;\nlisten 80;\n")
        self.assertFalse(next(x for x in r if x["cve"] == "CVE-2026-141138")["config_meets_condition"])

    def test_fixed_versions(self):
        self.assertTrue(version_fixed("1.31.11"))
        self.assertTrue(version_fixed("1.30.9"))
        self.assertFalse(version_fixed("1.31.10"))
        self.assertFalse(version_fixed("1.30.8"))
        self.assertFalse(version_fixed("1.28.2"))
        self.assertTrue(version_fixed("1.32.0"))


if __name__ == "__main__":
    unittest.main()
