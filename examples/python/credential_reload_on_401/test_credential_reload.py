"""Tests for the certificate-bound token model. Author: Sandeep Belgavi."""
import json
import unittest
from pathlib import Path

import credential_reload as c


class CredentialReloadTests(unittest.TestCase):
    def test_recorded_output(self):
        expected = json.loads(Path(__file__).with_name("expected_output.json").read_text(encoding="utf-8"))
        fresh = {"simulate": [c.simulate(p, r) for r in (1000, 3200) for p in ("none", "token_only", "token_and_cert")],
                 "concurrent_401s": [c.concurrent_401s(5, x) for x in (False, True)],
                 "stale_writeback": [c.stale_writeback(g) for g in (False, True)]}
        self.assertEqual(fresh, expected)

    def test_new_certificate_old_token_is_fixed_by_token_refresh(self):
        self.assertEqual(c.simulate("none", 1000)["failed"], 33)
        self.assertEqual(c.simulate("token_only", 1000)["failed"], 0)

    def test_new_token_old_certificate_needs_the_certificate_reload(self):
        self.assertEqual(c.simulate("token_only", 3200)["failed"], 2)
        self.assertEqual(c.simulate("token_and_cert", 3200)["failed"], 0)

    def test_reloading_both_never_fails_for_any_rotation_time(self):
        for rotate_at in range(0, 7200, 35):
            self.assertEqual(c.simulate("token_and_cert", rotate_at)["failed"], 0, rotate_at)

    def test_claim_allows_one_exchange(self):
        self.assertEqual(c.concurrent_401s(5, True)["token_exchanges"], 1)
        self.assertEqual(c.concurrent_401s(5, False)["token_exchanges"], 5)

    def test_generation_drops_the_late_stale_write(self):
        self.assertEqual(c.stale_writeback(False)["cached"], "token bound to cert-1")
        self.assertEqual(c.stale_writeback(True)["cached"], "token bound to cert-2")


if __name__ == "__main__":
    unittest.main()
