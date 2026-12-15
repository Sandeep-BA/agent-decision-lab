"""Tests for the Alt-Svc cache model. Author: Sandeep Belgavi."""
import itertools
import json
import unittest
from pathlib import Path

import alt_svc_cache as a


class AltSvcTests(unittest.TestCase):
    def test_recorded_output(self):
        expected = json.loads(Path(__file__).with_name("expected_output.json").read_text(encoding="utf-8"))
        got = json.loads(json.dumps({k: a.simulate(**v) for k, v in a.SCENARIOS.items()}))
        self.assertEqual(got, expected)

    def test_blocked_udp_from_request_6(self):
        r = a.simulate()
        self.assertEqual((r["h3"], r["tcp"], r["fallbacks"], r["added_delay_ms"]), (4, 20, 6, 18000))
        fallback_requests = [i for i, e in r["events"] if e.startswith("fallback")]
        self.assertEqual(fallback_requests, [6, 7, 8, 10, 14, 22])
        skips = [int(e.split()[-2]) for _, e in r["events"] if e.startswith("fallback")]
        self.assertEqual(skips, [300, 600, 1200, 2400, 4800, 9600])

    def test_open_path_uses_http3_after_first_request(self):
        r = a.simulate(udp="open")
        self.assertEqual((r["h3"], r["tcp"]), (23, 1))

    def test_connect_wait_is_capped_at_three_seconds(self):
        self.assertEqual(a.simulate(connect_timeout_ms=10000)["effective_timeout_ms"], 3000)
        self.assertEqual(a.simulate(connect_timeout_ms=1000)["effective_timeout_ms"], 1000)

    def test_other_host_needs_opt_in(self):
        self.assertEqual(a.simulate(alt_host="other", udp="open")["h3"], 0)
        self.assertEqual(a.simulate(alt_host="other", other_hosts=True, udp="open")["h3"], 23)

    def test_age_counts_against_max_age(self):
        r = a.simulate(advertise="first", ma=3600, age=600, udp="open")
        self.assertIn((1, "remember 3000 s"), r["events"])
        self.assertEqual(r["h3"], 4)
        self.assertEqual(a.simulate(advertise="first", ma=3600, age=4000, udp="open")["h3"], 0)

    def test_max_age_capped_at_a_week(self):
        r = a.simulate(advertise="first", ma=30 * a.DAY, udp="open", interval_min=1440, requests=10)
        self.assertEqual(r["h3"], 6)  # requests 2..7 fall inside seven days, request 8 is at day 7

    def test_parse_alt_svc(self):
        self.assertEqual(a.parse_alt_svc('h3=":443"; ma=60', "o"), ("o", 443, 60))
        self.assertEqual(a.parse_alt_svc('h2=":443", h3="alt.example:8443"', "o"), ("alt.example", 8443, a.DAY))
        self.assertIsNone(a.parse_alt_svc("h2=\":443\"", "o"))

    def test_skip_never_exceeds_a_day(self):
        for interval in (1, 5, 30, 120):
            r = a.simulate(udp="blocked", requests=200, interval_min=interval)
            self.assertLessEqual(r["longest_broken_s"], a.DAY)

    def test_invariants_over_a_grid(self):
        for udp, adv, ma, age in itertools.product(("open", "blocked", "blocked_from"), ("every", "first"), (0, 3600, a.DAY), (0, 600)):
            r = a.simulate(udp=udp, advertise=adv, ma=ma, age=age)
            self.assertEqual(r["h3"] + r["tcp"], 24)
            self.assertEqual(r["added_delay_ms"], r["fallbacks"] * r["effective_timeout_ms"])


if __name__ == "__main__":
    unittest.main()
