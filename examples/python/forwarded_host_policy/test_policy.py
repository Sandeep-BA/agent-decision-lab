"""Tests for the Micronaut 5.3 preflight. Author: Sandeep Belgavi."""
import json
import unittest
from pathlib import Path

from policy import check, check_keys, host_allowed_on_loopback, is_loopback_bind

HERE = Path(__file__).parent
DEPS = {d["name"]: d for d in json.loads((HERE / "deployments.json").read_text(encoding="utf-8"))["deployments"]}


class Micronaut53(unittest.TestCase):
    def test_expected_output_matches(self):
        expected = json.loads((HERE / "expected_output.json").read_text(encoding="utf-8"))
        self.assertEqual({n: check(d) for n, d in DEPS.items()}, expected)

    def test_misspelt_key(self):
        self.assertEqual(len(check_keys(["micronaut.server.host-resolution.allow-x-forwarded"])), 1)
        self.assertEqual(check_keys(["micronaut.server.host-resolution.allow-xforwarded"]), [])

    def test_loopback_bind_detection(self):
        for a in ("127.0.0.1", "127.8.9.10", "::1", "[::1]", "localhost"):
            self.assertTrue(is_loopback_bind(a), a)
        for a in ("0.0.0.0", "::", "10.0.0.5"):
            self.assertFalse(is_loopback_bind(a), a)

    def test_allowed_hosts_on_loopback(self):
        dep = {"bind": "127.0.0.1", "allowed_hosts_on_loopback": ["Helpdesk.Test"]}
        for h in ("localhost", "app.localhost:8080", "127.0.0.1:8080", "[::1]:8080", "helpdesk.test:8080",
                  "[::ffff:127.0.0.1]"):
            self.assertTrue(host_allowed_on_loopback(h, dep), h)
        for h in ("rebinding.example", "192.168.1.4:8080"):
            self.assertFalse(host_allowed_on_loopback(h, dep), h)

    def test_wildcard_bind_and_proxy_protocol_not_checked(self):
        self.assertEqual(check({"bind": "0.0.0.0", "reached_as": ["anything.example"]}), [])
        self.assertEqual(check({"bind": "127.0.0.1", "proxy_protocol": True, "reached_as": ["x.example"]}), [])

    def test_check_can_be_disabled(self):
        self.assertEqual(check({"bind": "127.0.0.1", "loopback_host_check": False, "reached_as": ["x.example"]}), [])

    def test_forwarded_without_proxy(self):
        f = check({"bind": "0.0.0.0", "config_keys": ["micronaut.server.host-resolution.allow-forwarded"]})
        self.assertTrue(any("clients can choose the host" in x for x in f))

    def test_guide_fixture(self):
        self.assertEqual(check(DEPS["internal-reports"]), [])
        self.assertEqual(check(DEPS["helpdesk-local-jenya-fixed"]), [])
        self.assertEqual(len(check(DEPS["storefront-behind-lb"])), 2)


if __name__ == "__main__":
    unittest.main()
