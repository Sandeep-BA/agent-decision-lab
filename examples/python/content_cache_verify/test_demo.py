"""The attack, the fix, and the entry the fix leaves behind. Author: Sandeep Belgavi."""
import tempfile, unittest
from cache import ContentCache, DigestMismatch, audit, sha256
from demo import RESULTS


class CacheTests(unittest.TestCase):
    def test_without_verification_trusted_request_gets_planted_bytes(self):
        r = RESULTS["verify_off"]
        self.assertEqual((r["step1_untrusted"], r["step2_trusted_renders"], r["trusted_repo_downloads"]), ("ok", "SUBSTITUTED-by-repo-A", 0))
        self.assertEqual(r["audit_mismatched_keys"], 1)

    def test_with_verification_planted_download_is_rejected(self):
        r = RESULTS["verify_on"]
        self.assertTrue(r["step1_untrusted"].startswith("rejected: downloaded content digest mismatched"))
        self.assertEqual((r["step2_trusted_renders"], r["trusted_repo_downloads"], r["audit_mismatched_keys"]), ("trusted-repo-B", 1, 0))

    def test_verification_on_write_does_not_clean_old_entries(self):
        r = RESULTS["verify_on_after_old_poisoning"]
        self.assertEqual((r["step2_trusted_renders"], r["audit_mismatched_keys"]), ("SUBSTITUTED-by-repo-A", 1))

    def test_put_without_claim_uses_actual_digest(self):
        with tempfile.TemporaryDirectory() as d:
            c = ContentCache(d)
            self.assertEqual(c.put("", b"x"), sha256(b"x"))
            with self.assertRaises(DigestMismatch):
                c.put(sha256(b"y"), b"x")
            self.assertEqual(audit(c), [])


if __name__ == "__main__":
    unittest.main()
