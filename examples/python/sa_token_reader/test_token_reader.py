"""Tests for projected-token rotation handling. Author: Sandeep Belgavi."""
import json
import tempfile
import unittest
from pathlib import Path

import token_reader as t

HERE = Path(__file__).parent


class Rotation(unittest.TestCase):
    def test_kubelet_replaces_at_80_percent(self):
        with tempfile.TemporaryDirectory() as d:
            clock = t.FakeClock(0)
            k = t.Kubelet(Path(d) / "token", 600, clock)
            clock.now = 479
            k.tick()
            self.assertEqual(k.serial, 1)
            clock.now = 480
            k.tick()
            self.assertEqual(k.serial, 2)
            self.assertTrue((Path(d) / "token").read_text().startswith("token-2-"))

    def test_sync_delay_postpones_the_file_update(self):
        with tempfile.TemporaryDirectory() as d:
            clock = t.FakeClock(0)
            k = t.Kubelet(Path(d) / "token", 600, clock, sync_delay=60)
            for now in (480, 500):
                clock.now = now
                k.tick()
            self.assertTrue((Path(d) / "token").read_text().startswith("token-1-"))
            clock.now = 540
            k.tick()
            self.assertTrue((Path(d) / "token").read_text().startswith("token-2-"))

    def test_startup_cached_client_fails_at_expiry(self):
        r = t.simulate(3600, "startup")
        self.assertEqual(r["first_unauthorized_at"], 3600)

    def test_five_minute_reread_is_safe_for_one_hour_tokens(self):
        self.assertEqual(t.worst_phase(3600, 300)["unauthorized"], 0)

    def test_five_minute_reread_fails_for_ten_minute_tokens(self):
        self.assertGreater(t.worst_phase(600, 300)["unauthorized"], 0)

    def test_retry_on_401_recovers(self):
        self.assertEqual(t.worst_phase(600, 300, retry=True)["unauthorized"], 0)

    def test_one_minute_reread_is_safe_for_ten_minute_tokens(self):
        self.assertEqual(t.worst_phase(600, 60)["unauthorized"], 0)

    def test_rule_of_thumb_matches_simulation(self):
        # 0.8 T + R must stay below T
        for ttl, r in ((600, 300), (600, 60), (3600, 300), (7200, 300), (1200, 300)):
            safe = 0.8 * ttl + r < ttl
            self.assertEqual(t.worst_phase(ttl, r)["unauthorized"] == 0, safe, (ttl, r))

    def test_expected_output(self):
        self.assertEqual(t.demo(), json.loads((HERE / "expected_output.json").read_text()))


if __name__ == "__main__":
    unittest.main()
