"""Author: Sandeep Belgavi. Expected outcomes of the command-expiration replay (same figures as the article)."""
import json
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

import example

HERE = Path(__file__).parent


class Expiration(unittest.TestCase):
    def test_expected_file_matches(self):
        self.assertEqual(example.summary(), json.loads((HERE / "expected.json").read_text(encoding="utf-8")))

    def test_article_table(self):
        s = example.summary()
        self.assertEqual(s["none"], {"executed": 6, "correctly_skipped": 0, "wrongly_executed": 3, "wrongly_skipped": 0})
        self.assertEqual(s["broker_ttl"], {"executed": 3, "correctly_skipped": 2, "wrongly_executed": 1, "wrongly_skipped": 1})
        self.assertEqual(s["valid_until"], {"executed": 3, "correctly_skipped": 3, "wrongly_executed": 0, "wrongly_skipped": 0})

    def test_broker_ttl_errors_are_the_refund_and_the_cancellation(self):
        rows = {r["case"]: r for r in example.replay("broker_ttl")["rows"]}
        self.assertTrue(rows["CASE-7103"]["still_valid"] and not rows["CASE-7103"]["ran"])
        self.assertTrue(not rows["CASE-7105"]["still_valid"] and rows["CASE-7105"]["ran"])

    def test_deadline_only_shortens(self):
        now = datetime(2026, 12, 3, 10, 0, tzinfo=timezone.utc)
        late = example.new_command("c", "CASE-1", "hold_copy", now, 1, hard_deadline=now + timedelta(days=1))
        self.assertEqual(late.valid_until, now + timedelta(minutes=30))
        early = example.new_command("c", "CASE-1", "issue_refund", now, 1, hard_deadline=now + timedelta(hours=1))
        self.assertEqual(early.valid_until, now + timedelta(hours=1))

    def test_version_check_catches_changed_case(self):
        now = datetime(2026, 12, 3, 10, 0, tzinfo=timezone.utc)
        cmd = example.new_command("c", "CASE-1", "issue_refund", now, case_version=4)
        self.assertIsNone(example.check(cmd, now + timedelta(minutes=5), 4))
        self.assertEqual(example.check(cmd, now + timedelta(minutes=5), 5), "stale")
        self.assertEqual(example.check(cmd, now + timedelta(hours=24), 4), "expired")


if __name__ == "__main__":
    unittest.main()
