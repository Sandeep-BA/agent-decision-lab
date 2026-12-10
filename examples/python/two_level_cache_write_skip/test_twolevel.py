"""Tests for the two-level cache write-skip behaviour and both fixes. Author: Sandeep Belgavi."""
import unittest

from twolevel import FakeExternal, TwoLevelClient, simulate


class TwoLevelTests(unittest.TestCase):
    def test_skip_never_refreshes_expiry(self):
        ext = FakeExternal(); c = TwoLevelClient(ext, ttl=100)
        self.assertEqual(c.set("k", "v", 0), "write")
        for t in (10, 50, 90):
            self.assertEqual(c.set("k", "v", t), "skip")
        self.assertIsNone(ext.get("k", 100))          # both tiers expire together
        self.assertIsNone(c._fresh("k", 100))

    def test_half_life_rewrites_after_half(self):
        ext = FakeExternal(); c = TwoLevelClient(ext, ttl=100, policy="skip_half_life")
        c.set("k", "v", 0)
        self.assertEqual(c.set("k", "v", 49), "skip")
        self.assertEqual(c.set("k", "v", 50), "write_refresh")
        self.assertEqual(ext.get("k", 120), "v")

    def test_marker_detects_flush(self):
        ext = FakeExternal(); c = TwoLevelClient(ext, ttl=3600, marker=True, marker_interval=30)
        c.set("k", "v", 0)
        ext.flush()
        self.assertEqual(c.set("k", "v", 40), "write_after_data_loss")
        self.assertEqual(ext.get("k", 41), "v")
        self.assertEqual(c.memory_flushes, 1)

    def test_marker_check_is_rate_limited(self):
        ext = FakeExternal(); c = TwoLevelClient(ext, ttl=3600, marker=True, marker_interval=30)
        c.set("k", "v", 0)
        c.set("k", "v", 31)           # checks marker, present
        ext.flush()
        self.assertEqual(c.set("k", "v", 40), "skip")    # within 30 s of the last check
        self.assertEqual(c.set("k", "v", 61), "write_after_data_loss")

    def test_simulation_matches_lab_defaults(self):
        self.assertEqual(simulate()["cold_reconciles"], 2)
        self.assertEqual(simulate()["missed_reads"], 20)
        self.assertEqual(simulate("skip_half_life", True)["cold_reconciles"], 0)
        self.assertEqual(simulate("skip_half_life", True)["missed_reads"], 2)
        self.assertEqual(simulate("skip_always", True)["cold_reconciles"], 1)
        self.assertEqual(simulate("skip_half_life", False, flush_at=0)["missed_reads"], 0)


if __name__ == "__main__":
    unittest.main()
