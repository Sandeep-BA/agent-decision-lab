"""Tests for the CDC consumer rules on recorded PostgreSQL 18.4 events. Author: Sandeep Belgavi."""
import json
import unittest
from pathlib import Path

import consumer as c


class Parse(unittest.TestCase):
    def test_default_identity_has_markers_and_no_old_row(self):
        events = c.load("default")
        self.assertEqual(len(events), 3)
        self.assertTrue(all(e["old"] is None for e in events))
        markers = sum(v is c.UNCHANGED for e in events for v in e["new"].values())
        self.assertEqual(markers, 5)
        self.assertEqual(events[1]["new"]["notes"], "d4bc6d5c...(12000 chars)")

    def test_full_identity_carries_the_old_row(self):
        events = c.load("full")
        self.assertTrue(all(e["old"] is not None for e in events))
        self.assertEqual(events[0]["old"]["status"], "open")
        self.assertTrue(events[0]["old"]["attachment"].startswith('{"scan"'))

    def test_quoted_value_with_spaces_and_escaped_quote(self):
        e = c.parse_event("table t: UPDATE: id[integer]:1 note[text]:'it''s a b' big[text]:unchanged-toast-datum")
        self.assertEqual(e["new"]["note"], "it's a b")
        self.assertIs(e["new"]["big"], c.UNCHANGED)


class Rules(unittest.TestCase):
    def test_writing_the_marker_corrupts_the_target(self):
        for rule in ("overwrite_null", "placeholder"):
            for identity in ("default", "full"):
                self.assertEqual(c.replay(identity, rule, True)["wrong_columns"], ["attachment", "notes"])

    def test_keep_previous_needs_a_snapshot(self):
        self.assertTrue(c.replay("default", "keep_previous", True)["correct"])
        r = c.replay("default", "keep_previous", False)
        self.assertEqual((r["unfilled_markers"], r["wrong_columns"]), (4, ["attachment"]))

    def test_old_row_needs_replica_identity_full(self):
        self.assertEqual(c.replay("default", "from_old_tuple", False)["unfilled_markers"], 5)
        self.assertTrue(c.replay("full", "from_old_tuple", False)["correct"])

    def test_refetch_converges_but_skips_versions(self):
        self.assertTrue(c.replay("default", "refetch", False)["correct"])
        target = dict(c.INITIAL)
        c.apply("refetch", target, c.load("default")[0], c.SOURCE_FINAL)
        self.assertEqual(target["notes"], c.SOURCE_FINAL["notes"], "first event already sees the later notes")

    def test_expected_output(self):
        self.assertEqual(c.demo(), json.loads((Path(__file__).parent / "expected_output.json").read_text()))


if __name__ == "__main__":
    unittest.main()
