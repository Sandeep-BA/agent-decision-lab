"""Tests for per-run tool memoization. Author: Sandeep Belgavi."""
import json
import unittest
from pathlib import Path

import memo as m


class Replay(unittest.TestCase):
    def test_four_modes(self):
        got = {r["mode"]: (r["backend_calls"], r["memo_hits"], r["stale_results"])
               for r in (m.replay(x) for x in ("none", "naive", "canonical_no_invalidate", "canonical"))}
        self.assertEqual(got, {"none": (14, 0, 0), "naive": (7, 7, 2),
                               "canonical_no_invalidate": (6, 8, 2), "canonical": (7, 7, 0)})

    def test_canonical_key_ignores_argument_order(self):
        self.assertEqual(m.canonical_key("t", {"a": 1, "b": 2}), m.canonical_key("t", {"b": 2, "a": 1}))
        self.assertNotEqual(m.naive_key("t", {"a": 1, "b": 2}), m.naive_key("t", {"b": 2, "a": 1}))

    def test_canonical_key_keeps_types(self):
        self.assertNotEqual(m.canonical_key("t", {"id": 1}), m.canonical_key("t", {"id": "1"}))

    def test_polling_tool_is_never_memoized(self):
        memo = m.RunMemo(m.SPECS, m.BookStoreBackend())
        first = memo.call("check_refund_status", {"case_id": "CASE-6410"})
        second = memo.call("check_refund_status", {"case_id": "CASE-6410"})
        self.assertEqual((first["refund"], second["refund"]), ("pending", "settled"))

    def test_write_drops_only_entries_it_touches(self):
        memo = m.RunMemo(m.SPECS, m.BookStoreBackend())
        memo.call("get_order", {"order_id": "ORD-881", "include_items": True})
        memo.call("list_case_notes", {"case_id": "CASE-6410"})
        memo.call("add_case_note", {"case_id": "CASE-6410", "text": "x"})
        self.assertEqual(len(memo.entries), 1)
        self.assertTrue(next(iter(memo.entries)).startswith("get_order:"))

    def test_errors_are_not_memoized(self):
        calls = []

        def flaky(tool, args):
            calls.append(tool)
            return {"error": "timeout"} if len(calls) == 1 else {"ok": True}
        memo = m.RunMemo(m.SPECS, flaky)
        memo.call("get_return_policy", {"category": "books"})
        self.assertEqual(memo.call("get_return_policy", {"category": "books"}), {"ok": True})

    def test_hit_returns_a_copy(self):
        memo = m.RunMemo(m.SPECS, m.BookStoreBackend())
        memo.call("list_case_notes", {"case_id": "CASE-6410"})["notes"].append("mutated by caller")
        self.assertEqual(len(memo.call("list_case_notes", {"case_id": "CASE-6410"})["notes"]), 1)

    def test_expected_output(self):
        expected = json.loads((Path(__file__).parent / "expected_output.json").read_text())
        self.assertEqual([m.replay(x) for x in ("none", "naive", "canonical_no_invalidate", "canonical")], expected)


if __name__ == "__main__":
    unittest.main()
