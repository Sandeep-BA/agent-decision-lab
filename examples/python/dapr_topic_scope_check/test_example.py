"""Author: Sandeep Belgavi. Expected verdicts (same rows as the article table, plus the cases/# note)."""
import json
import unittest
from pathlib import Path

import example

HERE = Path(__file__).parent
FIX = example.load_fixture()


class Audit(unittest.TestCase):
    def setUp(self):
        self.rows = {(r["app"], r["topic"], i): r["verdict"] for i, r in enumerate(example.audit(FIX["metadata"], FIX["subscriptions"]))}
        self.by = [r["verdict"] for r in example.audit(FIX["metadata"], FIX["subscriptions"])]

    def test_expected_file(self):
        self.assertEqual(example.audit(FIX["metadata"], FIX["subscriptions"]),
                         json.loads((HERE / "expected.json").read_text(encoding="utf-8")))

    def test_article_rows(self):
        self.assertEqual(self.by[:6], [
            "unchanged", "unchanged",
            "refused: wildcard on a component with protectedTopics",
            "refused: wildcard on a component with protectedTopics",
            "unchanged",
            "refused: topicsPattern in subscription metadata"])

    def test_scope_match_is_exact_string(self):
        self.assertEqual(self.by[6], "refused: wildcard on a component with protectedTopics")  # cases/# is not cases/+

    def test_no_restrictions_means_no_change(self):
        rows = example.audit({}, FIX["subscriptions"])
        self.assertTrue(all(r["verdict"] == "unchanged" for r in rows))

    def test_wildcard_detection(self):
        for t in ("a/#", "a/+/b", "*", "orders.>", "$share/g/orders"):
            self.assertTrue(example.is_wildcard(t), t)
        self.assertFalse(example.is_wildcard("refunds/approved"))

    def test_delivery_filter(self):
        protected, scopes = {"refunds/approved"}, example.parse_scopes(FIX["metadata"]["subscriptionScopes"])
        self.assertFalse(example.delivery_allowed("analytics", protected, scopes, "refunds/approved", "refunds/+"))
        self.assertTrue(example.delivery_allowed("ledger", protected, scopes, "refunds/approved", "refunds/+"))
        self.assertTrue(example.delivery_allowed("search", protected, scopes, "orders/created", "orders/created"))


if __name__ == "__main__":
    unittest.main()
