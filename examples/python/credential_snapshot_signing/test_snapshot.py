"""Tests for torn credential reads and the frozen snapshot. Author: Sandeep Belgavi."""
import unittest

from snapshot import demo


class SnapshotTests(unittest.TestCase):
    def test_long_lived_credentials_sign_consistently(self):
        r = demo(3600, 900, False)
        self.assertEqual(r["renewals_while_signing"], 0)
        self.assertTrue(r["accepted"])

    def test_short_lived_credentials_tear_without_snapshot(self):
        r = demo(840, 900, False)
        self.assertEqual(r["renewals_while_signing"], 3)
        self.assertEqual(r["key_id"], "example-access-key-2")
        self.assertEqual(r["token"], "example-session-token-4")
        self.assertFalse(r["accepted"])

    def test_frozen_snapshot_is_consistent(self):
        r = demo(840, 900, True)
        self.assertEqual(r["renewals_while_signing"], 1)
        self.assertTrue(r["accepted"])
        self.assertEqual(r["key_id"][-1], r["token"][-1])


if __name__ == "__main__":
    unittest.main()
