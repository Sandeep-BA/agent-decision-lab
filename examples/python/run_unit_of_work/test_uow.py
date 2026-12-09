"""Tests for the staged unit of work. Author: Sandeep Belgavi."""
import json
import unittest
from pathlib import Path

import uow


class StagedRun(unittest.TestCase):
    def test_crash_before_each_write_leaves_database_unchanged(self):
        for k in range(1, 6):
            db = uow.new_db()
            before = uow.snapshot(db)
            with self.assertRaises(uow.Crash):
                uow.run_staged(db, crash_before=k)
            self.assertEqual(uow.snapshot(db), before, f"crash before write {k}")

    def test_per_tool_crash_leaves_partial_effects(self):
        for k in range(2, 6):
            db = uow.new_db()
            with self.assertRaises(uow.Crash):
                uow.run_per_tool(db, crash_before=k)
            s = uow.snapshot(db)
            self.assertEqual(s["case"][1], "open")
            self.assertEqual(s["received"], 1, "write 1 already committed")

    def test_concurrent_edit_is_a_conflict_and_writes_nothing(self):
        db = uow.new_db()
        with self.assertRaises(uow.Conflict):
            uow.run_staged(db, before_write=uow.geetha_edits_at(3))
        s = uow.snapshot(db)
        self.assertEqual(s["ledger"], [])
        self.assertEqual(s["case"][0], 12.0)

    def test_rerun_uses_the_new_amount(self):
        db = uow.new_db()
        r = uow.run_staged_with_rerun(db, before_write=uow.geetha_edits_at(3))
        self.assertEqual((r["attempts"], r["conflicts"], r["written"]), (2, 1, 5))
        s = uow.snapshot(db)
        self.assertEqual(s["ledger"], [(12.0,)])
        self.assertEqual(s["case"][:2], (12.0, "closed"))

    def test_per_tool_loses_the_edit(self):
        db = uow.new_db()
        uow.run_per_tool(db, before_write=uow.geetha_edits_at(3))
        s = uow.snapshot(db)
        self.assertEqual(s["ledger"], [(18.5,)])
        self.assertEqual(s["case"][0], 18.5, "close wrote the stale row back over 12.00")

    def test_no_edit_commits_once(self):
        db = uow.new_db()
        self.assertEqual(uow.run_staged(db), 5)
        self.assertEqual(uow.snapshot(db)["case"][3], 2)

    def test_expected_output(self):
        expected = json.loads((Path(__file__).parent / "expected_output.json").read_text())
        self.assertEqual(json.loads(json.dumps(uow.demo())), expected)


if __name__ == "__main__":
    unittest.main()
