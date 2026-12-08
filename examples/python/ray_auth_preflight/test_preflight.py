"""Tests for the Ray 2.61 authentication preflight. Author: Sandeep Belgavi."""
import json
import unittest
from pathlib import Path

from preflight import check

HERE = Path(__file__).parent
DEPS = {d["name"]: d for d in json.loads((HERE / "deployments.json").read_text(encoding="utf-8"))["deployments"]}


class Preflight(unittest.TestCase):
    def test_expected_output_matches(self):
        expected = json.loads((HERE / "expected_output.json").read_text(encoding="utf-8"))
        self.assertEqual({n: check(d) for n, d in DEPS.items()}, expected)

    def test_missing_tokens_and_scrapes(self):
        f = check(DEPS["recommendations-training"])
        self.assertIn("node gpu-worker-1 has no token and will be rejected", f)
        self.assertIn("client notebook-geetha has no token and will be rejected", f)
        self.assertIn("scrape job prometheus-ray will get 401", f)

    def test_empty_mode_fails(self):
        self.assertIn("RAY_AUTH_MODE='' fails at startup in 2.61", check(DEPS["search-embeddings-serve"]))

    def test_disabled_cluster_proxy(self):
        self.assertEqual(check(DEPS["batch-inference-open"]),
                         ["proxy dashboard-sso-proxy must strip Authorization headers"])

    def test_kuberay_versions(self):
        self.assertTrue(any("stays off" in x for x in check(DEPS["kuberay-1-8-unchanged-manifest"])))
        self.assertTrue(any("1.7" in x for x in check(DEPS["kuberay-1-7-unchanged-manifest"])))

    def test_ready(self):
        self.assertEqual(check(DEPS["ready"]), [])

    def test_skip_metrics_auth(self):
        dep = dict(DEPS["recommendations-training"], skip_metrics_auth=True)
        self.assertFalse(any("401" in x for x in check(dep)))


if __name__ == "__main__":
    unittest.main()
