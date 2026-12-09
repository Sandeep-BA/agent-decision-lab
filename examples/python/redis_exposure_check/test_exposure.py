"""Tests for the offline Redis and Valkey exposure check. Author: Sandeep Belgavi."""
import json
import unittest
from pathlib import Path

import exposure as e

HERE = Path(__file__).parent


class Rules(unittest.TestCase):
    def test_versions(self):
        self.assertEqual(e.version_status("valkey", "9.2.1"), "upgrade_to_9.2.2")
        self.assertEqual(e.version_status("valkey", "9.2.2"), "patched")
        self.assertEqual(e.version_status("valkey", "8.1.13"), "patched")
        self.assertEqual(e.version_status("redis", "8.2.12"), "upgrade_to_8.2.13")
        self.assertEqual(e.version_status("redis", "8.12.10"), "patched", "numeric, not string, comparison")
        self.assertEqual(e.version_status("redis", "7.4.6"), "no_patched_release_listed_for_this_line")

    def test_server_version_needs_a_version_line(self):
        with self.assertRaises(ValueError):
            e.server_version("# Server\nredis_mode:standalone\n")

    def test_channel_rules_are_ordered(self):
        self.assertTrue(e.may_publish_hello(["on", "&*"]))
        self.assertFalse(e.may_publish_hello(["on", "&*", "resetchannels", "&orders:events"]))
        self.assertTrue(e.may_publish_hello(["on", "resetchannels", "&__sentinel__:*"]))
        self.assertTrue(e.can_publish_anywhere(["allchannels"]))

    def test_script_debug_rules_are_ordered(self):
        self.assertTrue(e.may_script_debug(["+@all"]))
        self.assertFalse(e.may_script_debug(["+@all", "-script|debug"]))
        self.assertTrue(e.may_script_debug(["-@all", "+@scripting"]))
        self.assertFalse(e.may_script_debug(["+@read", "+@write"]))

    def test_default_user(self):
        self.assertTrue(e.default_user_open(["on", "nopass", "~*", "&*", "+@all"]))
        self.assertFalse(e.default_user_open(["off", "nopass"]))

    def test_injected_sentinel_line_is_found(self):
        r = e.sentinel_findings({}, "port 26379\nsentinel client-reconfig-script p /tmp/x.sh\n", {"port 26379"})
        self.assertEqual(r["unexpected_lines"], ["sentinel client-reconfig-script p /tmp/x.sh"])
        self.assertFalse(r["hostname_mode_on"])

    def test_fixtures(self):
        before, after, old = [e.assess(d) for d in json.loads((HERE / "fixtures.json").read_text())]
        self.assertEqual(before["users_publish_hello"], ["default", "orders_app"])
        self.assertEqual(before["users_script_debug"], ["default", "orders_app", "sentinel_user"])
        self.assertTrue(before["default_user_open"])
        self.assertTrue(before["sentinel"]["hostname_mode_on"])
        self.assertEqual(len(before["sentinel"]["unexpected_lines"]), 1)
        self.assertFalse(after["exposed"], after["actions"])
        self.assertEqual(old["actions"], ["upgrade: no patched release listed for this line"])

    def test_expected_output(self):
        got = [e.assess(d) for d in json.loads((HERE / "fixtures.json").read_text())]
        self.assertEqual(got, json.loads((HERE / "expected_output.json").read_text()))


if __name__ == "__main__":
    unittest.main()
