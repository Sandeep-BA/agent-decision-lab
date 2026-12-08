"""Contract tests: the web and agent adapters reach the same outcome. Author: Sandeep Belgavi."""
import json
import unittest
from pathlib import Path

from demo import DATA, compare
from app import inventory

HERE = Path(__file__).parent


class ServicePort(unittest.TestCase):
    def test_expected_output_matches(self):
        expected = json.loads((HERE / "expected_output.json").read_text(encoding="utf-8"))
        self.assertEqual({"rows": compare(), "inventory": inventory(DATA["registry"])}, expected)

    def test_web_and_agent_agree(self):
        for row in compare():
            self.assertEqual(row["web"], row["agent"], row["request"])

    def test_direct_repository_skips_rules(self):
        rows = {r["request"]: r for r in compare()}
        self.assertEqual(rows["other customer's order"]["direct_repository"], "ok")
        self.assertEqual(rows["other customer's order"]["agent"], "order_not_found")
        self.assertEqual(rows["own order, shipped"]["direct_repository"], "ok")

    def test_agent_event_records_actor_and_case(self):
        row = compare()[0]
        self.assertEqual(row["agent_events"], [{"type": "AddressChanged", "order": "ORD-1042", "by": "agent", "case": "CASE-4410"}])

    def test_inventory_flags_non_services(self):
        findings = inventory(DATA["registry"])
        self.assertEqual(len(findings), 2)
        self.assertTrue(findings[0].startswith("set_order_address_row"))


if __name__ == "__main__":
    unittest.main()
