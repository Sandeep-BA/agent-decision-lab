"""Checks the recorded probe output and the probe's own guard logic. Author: Sandeep Belgavi."""
import json
import unittest
from pathlib import Path

HERE = Path(__file__).parent


def runs():
    return [json.loads(line) for line in (HERE / "probe_output.txt").read_text(encoding="utf-8").splitlines() if line.strip()]


class ProbeOutputTests(unittest.TestCase):
    def test_four_recorded_runs(self):
        self.assertEqual(sorted((r["node"], r["maxVersion"]) for r in runs()),
                         [("v24.23.0", "TLSv1.2"), ("v24.23.0", "TLSv1.3"), ("v24.24.0", "TLSv1.2"), ("v24.24.0", "TLSv1.3")])

    def test_old_release_resumes_into_authorized(self):
        for r in runs():
            if r["node"] == "v24.23.0":
                self.assertEqual(r["second_verified_with_session"], {"authorized": True, "authorizationError": None,
                                                                      "reused": True, "gotSession": False})

    def test_patched_release_refuses(self):
        for r in runs():
            if r["node"] == "v24.24.0":
                self.assertEqual(r["second_verified_with_session"]["error"], "ERR_TLS_CERT_ALTNAME_INVALID")

    def test_first_and_fresh_connections_never_authorized(self):
        for r in runs():
            self.assertFalse(r["first_unverified"]["authorized"])
            self.assertEqual(r["fresh_verified"]["error"], "ERR_TLS_CERT_ALTNAME_INVALID")


if __name__ == "__main__":
    unittest.main()
