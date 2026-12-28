"""Tests for the no-op update companion; the live test needs PG_DSN. Author: Sandeep Belgavi."""
import json
import os
import unittest
from pathlib import Path

DOC = json.loads((Path(__file__).parent / "measured_pg.json").read_text(encoding="utf-8"))
RUNS = [k for k, v in DOC.items() if isinstance(v, dict)]


class NoopTest(unittest.TestCase):
    def test_unchanged_rows_are_rewritten(self):
        r = DOC["update"]
        self.assertEqual((r["reported"], r["unchanged row rewritten"]), ("UPDATE 100000", True))
        self.assertGreater(r["table_mb"][1], 1.9 * r["table_mb"][0])

    def test_the_guard_touches_only_changed_rows(self):
        r = DOC["update with guard"]
        self.assertEqual((r["updated"], r["unchanged row rewritten"]), (1000, False))
        self.assertLess(r["wal_mb"] * 50, DOC["update"]["wal_mb"])

    def test_the_trigger_skips_rows_but_not_all_wal(self):
        self.assertEqual(DOC["update, skip trigger"]["updated"], 1000)
        self.assertGreater(DOC["update, skip trigger"]["wal_mb"], 10 * DOC["update with guard"]["wal_mb"])

    def test_a_timestamp_defeats_the_trigger(self):
        self.assertEqual(DOC["update sets synced_at, skip trigger"]["updated"], 100000)

    def test_a_guarded_upsert_returns_nothing_for_an_unchanged_row(self):
        self.assertEqual((DOC["guarded upsert returning, unchanged"], DOC["guarded upsert returning, changed"]), ([], [[5000]]))

    @unittest.skipUnless(os.environ.get("PG_DSN"), "set PG_DSN to a disposable database")
    def test_live_run_has_the_same_row_counts(self):
        from probe import main
        live = main(os.environ["PG_DSN"])
        for k in RUNS:
            for f in ("reported", "updated", "hot", "unchanged row rewritten"):
                self.assertEqual(live[k][f], DOC[k][f], (k, f))
            self.assertLess(abs(live[k]["wal_mb"] - DOC[k]["wal_mb"]), 0.2 * DOC[k]["wal_mb"] + 0.5, k)


if __name__ == "__main__":
    unittest.main()
