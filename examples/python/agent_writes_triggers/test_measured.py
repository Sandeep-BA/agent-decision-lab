"""Tests for the trigger companion; the live test needs PG_DSN. Author: Sandeep Belgavi."""
import json
import os
import unittest
from pathlib import Path

DOC = json.loads((Path(__file__).parent / "measured_pg.json").read_text(encoding="utf-8"))


def stable(doc):
    """Everything except the version and the counts left over from earlier transactions."""
    return {k: {a: b for a, b in v.items() if not a.startswith("unflushed")} if isinstance(v, dict) else v for k, v in doc.items() if k != "server"}


class TriggerTest(unittest.TestCase):
    def test_a_blocked_row_looks_like_a_missing_row(self):
        self.assertEqual((DOC["held"]["reported"], DOC["missing"]["reported"]), ("UPDATE 0", "UPDATE 0"))

    def test_the_stored_value_differs_from_the_sent_value(self):
        self.assertIn("900", DOC["capped"]["sql"])
        self.assertEqual(DOC["capped"]["returned"], [["CASE-1", 500]])

    def test_one_reported_row_three_tables(self):
        self.assertEqual(DOC["closed"]["reported"], "UPDATE 1")
        self.assertEqual(sorted(DOC["closed"]["receipt"]), ["cases", "mail_queue", "orders"])
        self.assertEqual(DOC["preview"]["receipt"], DOC["closed"]["receipt"])
        self.assertEqual(DOC["deleted"]["receipt"]["notes"]["del"], 3)

    def test_a_repeated_close_queues_a_second_mail(self):
        self.assertEqual([r[0] for r in DOC["mail rows"]], [2, 3])

    def test_the_deferred_check_fails_at_commit(self):
        self.assertEqual(DOC["rejected"]["returned"], [["CASE-4", "rejected"]])
        self.assertTrue(DOC["rejected"]["commit"].startswith("P0001"))
        self.assertEqual(DOC["case 4 afterwards"], "open")

    @unittest.skipUnless(os.environ.get("PG_DSN"), "set PG_DSN to a disposable database")
    def test_live_run_matches_the_record(self):
        from probe import main
        self.assertEqual(json.loads(json.dumps(stable(main(os.environ["PG_DSN"])))), stable(DOC))


if __name__ == "__main__":
    unittest.main()
