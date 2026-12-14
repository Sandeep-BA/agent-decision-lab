"""Tests for the Collector 0.167.0 pre-upgrade checker. Author: Sandeep Belgavi."""
import json
import unittest
from pathlib import Path

import collector_check as cc

FIX = Path(__file__).with_name("fixtures")


def load(name):
    return json.loads((FIX / name).read_text(encoding="utf-8"))


def codes(findings):
    return [f.code for f in findings]


class CollectorCheckTests(unittest.TestCase):
    def test_original_config_has_three_findings(self):
        self.assertEqual(codes(cc.check(load("bookstore_collector.json"), "0.166.0")),
                         ["BATCH_PROCESSOR_DEPRECATED", "QUEUE_HOLDS_LESS_AFTER_MIGRATION", "SERVER_CA_FILE_WITHOUT_CLIENT_CA"])

    def test_migrated_config_is_clean(self):
        self.assertEqual(cc.check(load("bookstore_collector_migrated.json"), "0.125.0"), [])

    def test_queue_capacity_estimate(self):
        f = next(x for x in cc.check(load("bookstore_collector.json"), "0.166.0") if x.code == "QUEUE_HOLDS_LESS_AFTER_MIGRATION")
        self.assertIn("8,192,000 items", f.message)
        self.assertIn("100,000 items", f.message)

    def test_double_batching(self):
        cfg = load("bookstore_collector.json")
        cfg["exporters"]["otlp"]["sending_queue"]["batch"] = {"enabled": True}
        self.assertIn("DOUBLE_BATCHING", codes(cc.check(cfg, "0.166.0")))

    def test_ca_pem_counts_and_client_ca_file_fixes(self):
        cfg = load("bookstore_collector_no_tls.json")
        tls = {"cert_file": "s.pem", "key_file": "k.pem", "ca_pem": "synthetic-ca-pem-placeholder"}
        cfg["receivers"]["otlp"]["protocols"]["grpc"]["tls"] = tls
        self.assertIn("SERVER_CA_FILE_WITHOUT_CLIENT_CA", codes(cc.check(cfg, "0.166.0")))
        tls["client_ca_file"] = "clients.pem"
        self.assertNotIn("SERVER_CA_FILE_WITHOUT_CLIENT_CA", codes(cc.check(cfg, "0.166.0")))

    def test_persistent_queue_only_flagged_from_before_0_130(self):
        cfg = load("bookstore_collector_migrated.json")
        cfg["exporters"]["otlp"]["sending_queue"]["storage"] = "file_storage/queue"
        self.assertEqual(codes(cc.check(cfg, "0.129.1")), ["PERSISTENT_QUEUE_STARTS_EMPTY"])
        self.assertEqual(cc.check(cfg, "0.130.0"), [])

    def test_recorded_binary_results_are_consistent(self):
        text = Path(__file__).with_name("recorded_otelcol.txt").read_text(encoding="utf-8")
        self.assertIn("0.167.0 validate fixtures/bookstore_collector.json exit=1", text)
        self.assertIn("0.167.0 validate fixtures/bookstore_collector_migrated.json exit=0", text)
        self.assertIn("The batch processor is deprecated", text)


if __name__ == "__main__":
    unittest.main()
