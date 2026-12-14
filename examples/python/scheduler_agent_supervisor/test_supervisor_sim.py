"""Tests for the scheduler, agent and supervisor simulation. Author: Sandeep Belgavi."""
import json
import unittest
from pathlib import Path

import supervisor_sim as s


class SupervisorTests(unittest.TestCase):
    def run_all(self):
        return {v: s.simulate(v, s.FAULTS) for v in ("blind", "versioned", "versioned_reconcile")}

    def test_recorded_output(self):
        expected = json.loads(Path(__file__).with_name("expected_output.json").read_text(encoding="utf-8"))
        fresh = [s.simulate(v, s.FAULTS) for v in ("blind", "versioned", "versioned_reconcile")]
        self.assertEqual(json.loads(json.dumps(fresh)), expected)

    def test_blind_supervisor_duplicates_and_overwrites(self):
        r = self.run_all()["blind"]
        self.assertEqual((r["duplicate_credits"], r["late_results_overwrote"]), (1, 1))

    def test_versions_stop_the_overwrite_but_not_the_duplicate(self):
        r = self.run_all()["versioned"]
        self.assertEqual((r["duplicate_credits"], r["late_results_overwrote"], r["late_results_rejected"]), (1, 0, 1))

    def test_reconcile_before_retry_stops_the_duplicate(self):
        r = self.run_all()["versioned_reconcile"]
        self.assertEqual((r["duplicate_credits"], r["reconciled_without_retry"], r["attempts"]), (0, 1, 12))

    def test_failing_step_escalates_and_blocks_its_case(self):
        for r in self.run_all().values():
            self.assertEqual((r["done"], r["escalated"]), (8, 1))
            self.assertIn((90, "supervisor escalated CASE-9102:classify_request after 3 attempts"), r["events"])

    def test_no_faults_means_every_step_finishes_once(self):
        for v in ("blind", "versioned", "versioned_reconcile"):
            r = s.simulate(v, {})
            self.assertEqual((r["done"], r["attempts"], r["duplicate_credits"]), (12, 12, 0))


if __name__ == "__main__":
    unittest.main()
