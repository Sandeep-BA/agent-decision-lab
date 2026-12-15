"""Tests for the scoped compaction selection model. Author: Sandeep Belgavi."""
import json
import unittest
from pathlib import Path

import scoped_compaction as s


class ScopedCompactionTests(unittest.TestCase):
    def test_recorded_output(self):
        expected = json.loads(Path(__file__).with_name("expected_output.json").read_text(encoding="utf-8"))
        self.assertEqual(s.report(), expected)

    def test_old_rules_never_trigger_for_the_task(self):
        count, sel = s.to_compact(s.bookstore_session(), None, None, 8000, 2, scoped=False)
        self.assertEqual((count, sel), (3100, []))

    def test_scope_compacts_on_its_agents_count(self):
        ev = s.bookstore_session()
        count, sel = s.to_compact(ev, "call-7", "refund_check", 8000, 2)
        self.assertEqual((count, len(sel)), (10000, 11))
        self.assertTrue(all(ev[i].scope == "call-7" for i in sel))

    def test_sub_agent_count_hides_the_task_without_agent_filter(self):
        count, sel = s.to_compact(s.bookstore_session(), "call-7", None, 8000, 2)
        self.assertEqual((count, sel), (1200, []))

    def test_sliding_window_skips_scoped_events(self):
        ev = s.bookstore_session()
        self.assertEqual(len(s.sliding_window_eligible(ev)), 5)
        self.assertTrue(all(ev[i].scope is None for i in s.sliding_window_eligible(ev)))

    def test_retention_keeps_the_tail(self):
        ev = s.bookstore_session()
        for retain in (0, 2, 4):
            _, sel = s.to_compact(ev, "call-7", "refund_check", 8000, retain)
            self.assertEqual(len(sel), 13 - retain)


if __name__ == "__main__":
    unittest.main()
