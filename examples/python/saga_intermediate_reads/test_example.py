"""Author: Sandeep Belgavi. Expected outcomes of the saga intermediate-read model."""
import json
import unittest
from pathlib import Path

import example

HERE = Path(__file__).parent
FIX = json.loads((HERE / "fixtures.json").read_text(encoding="utf-8"))["scenarios"]


class SagaIntermediateReads(unittest.TestCase):
    def test_expected_file_matches_model(self):
        expected = json.loads((HERE / "expected.json").read_text(encoding="utf-8"))
        for name, p in FIX.items():
            self.assertEqual(example.run(p)["metrics"], expected[name], name)

    def test_raw_read_reorders_on_a_reservation_that_is_released(self):
        m = example.run(FIX["raw_compensate"])["metrics"]
        self.assertEqual((m["decision"], m["availability_read"], m["availability_final"]), ("reorder", 1, 3))
        self.assertEqual(m["decided_on_undone_value"], "yes")

    def test_version_check_does_not_catch_a_dirty_read_that_commits_inside_the_window(self):
        self.assertEqual(example.run(FIX["version_compensate"])["metrics"]["decided_on_undone_value"], "yes")

    def test_version_check_catches_resolution_during_think_time(self):
        m = example.run(FIX["version_slow_think"])["metrics"]
        self.assertEqual((m["commits_rejected"], m["decision"]), (1, "no reorder"))

    def test_pending_flag_defers_and_decides_on_the_resolved_value(self):
        for name, decision in (("pending_compensate", "no reorder"), ("pending_complete", "reorder")):
            m = example.run(FIX[name])["metrics"]
            self.assertEqual((m["deferred"], m["decision"], m["decided_on_undone_value"]), ("yes", decision, "no"))

    def test_exposure_grows_with_the_saga_window(self):
        base = FIX["raw_compensate"]
        counts = [example.sweep(dict(base, reserve_at=10, resolve_at=10 + w, think=0))["undone"] for w in (1, 10, 30)]
        self.assertEqual(counts, [1, 10, 30])

    def test_changed_before_commit_grows_with_think_time(self):
        base = FIX["raw_compensate"]
        self.assertEqual([example.sweep(dict(base, think=t))["changed_before_commit"] for t in (0, 5, 20)], [0, 10, 30])

    def test_validation(self):
        bad = [dict(FIX["raw_compensate"], reserve_qty=9), dict(FIX["raw_compensate"], mode="eventual"),
               dict(FIX["raw_compensate"], resolve_at=5), dict(FIX["raw_compensate"], outcome="maybe")]
        for p in bad:
            with self.assertRaises(ValueError):
                example.run(p)


if __name__ == "__main__":
    unittest.main()
