"""Author: Sandeep Belgavi. The model must agree with the recorded package behaviour."""
import json
import unittest
from pathlib import Path

import example

HERE = Path(__file__).parent
FIX = json.loads((HERE / "fixtures.json").read_text(encoding="utf-8"))
LABEL = {"direct": "direct", "proxy A (env)": FIX["proxy_a"], "proxy B (proxy=)": FIX["proxy_b"]}


def model(v, s):
    return example.route(v, s["url"], s["env"], s.get("proxy"), s.get("trust_env", True), s.get("mounts"))


class ProxyPrecedence(unittest.TestCase):
    def test_model_matches_recorded_requests(self):
        # measured.jsonl: real requests through local listeners (probe.py), localhost target.
        rows = [json.loads(l) for l in (HERE / "measured.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
        self.assertEqual(len(rows), 18)
        by = {s["name"]: s for s in FIX["scenarios"]}
        for r in rows:
            self.assertEqual(model(r["sdk"], by[r["scenario"]])[0], LABEL[r["route"]], (r["sdk"], r["scenario"]))

    def test_model_matches_recorded_mounts(self):
        for v in example.VERSIONS:
            mounts = json.loads((HERE / f"mounts-{v}.json").read_text(encoding="utf-8"))
            self.assertEqual(mounts["anthropic"], v)
            for s in FIX["scenarios"]:
                hop, pattern = model(v, s)
                self.assertEqual({"route": hop, "matched_pattern": pattern}, mounts["routes"][s["name"]], (v, s["name"]))

    def test_upgrade_changes_exactly_these_scenarios(self):
        changed = [s["name"] for s in FIX["scenarios"] if model("2.13.0", s)[0] != model("2.14.0", s)[0]]
        self.assertEqual(changed, ["proxy= and HTTP_PROXY", "proxy= and ALL_PROXY", "proxy= and NO_PROXY=localhost",
                                   "proxy=, HTTP_PROXY, NO_PROXY=localhost", "trust_env=False and HTTP_PROXY",
                                   "API host: proxy= and HTTPS_PROXY", "API host: proxy= and NO_PROXY=.anthropic.com"])

    def test_no_proxy_suffix_rules(self):
        self.assertTrue(example.matches("all://*anthropic.com", "https", "api.anthropic.com"))
        self.assertTrue(example.matches("all://*anthropic.com", "https", "anthropic.com"))
        self.assertFalse(example.matches("all://*.anthropic.com", "https", "anthropic.com"))
        self.assertFalse(example.matches("all://*anthropic.com", "https", "notanthropic.com.evil.test"))
        self.assertEqual(example.env_mounts({"NO_PROXY": "*", "HTTPS_PROXY": "http://p:1"}), {})

    def test_bad_version(self):
        with self.assertRaises(ValueError):
            example.route("2.12.0", "https://api.anthropic.com", {})


if __name__ == "__main__":
    unittest.main()
