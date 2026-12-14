"""Tests for the generic-plan probe. Author: Sandeep Belgavi.

The recorded-result tests need only the standard library. The live test starts a
throwaway PostgreSQL cluster and runs when PG_BIN points at a directory holding
initdb and pg_ctl (and psycopg is installed); otherwise it is skipped.
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).parent
RECORDED = json.loads((HERE / "recorded_plans.json").read_text(encoding="utf-8"))


def generic_flags(rows):
    return [r["generic"] for r in rows]


class RecordedPlanTests(unittest.TestCase):
    def test_switch_to_generic_after_five_custom_plans(self):
        rows = RECORDED["limit_auto_common_first"]
        self.assertEqual(generic_flags(rows), [False] * 5 + [True] * 5)
        self.assertEqual([(r["generic_plans"], r["custom_plans"]) for r in rows][4:7], [(0, 5), (1, 5), (2, 5)])

    def test_generic_plan_is_slow_for_the_rare_value_with_limit(self):
        rows = RECORDED["limit_auto_common_first"]
        generic_rare = [r for r in rows if r["generic"] and r["value"] == "escalated"]
        custom = RECORDED["limit_force_custom_common_first"]
        custom_rare = [r for r in custom if r["value"] == "escalated"]
        self.assertTrue(generic_rare and custom_rare)
        self.assertGreater(min(r["execution_ms"] for r in generic_rare), 50 * max(r["execution_ms"] for r in custom_rare))

    def test_rare_first_still_goes_generic_for_the_limit_query(self):
        self.assertEqual(generic_flags(RECORDED["limit_auto_rare_first"])[5], True)

    def test_count_query_rare_first_stays_custom(self):
        self.assertEqual(generic_flags(RECORDED["auto_rare_first"]), [False] * 8)

    def test_force_custom_never_caches_a_generic_plan(self):
        for key in ("force_custom_common_first", "limit_force_custom_common_first"):
            self.assertTrue(all(r["generic_plans"] == 0 for r in RECORDED[key]), key)

    def test_composite_index_serves_the_generic_plan(self):
        rows = RECORDED["limit_auto_common_first_composite"]
        rare = [r for r in rows if r["generic"] and r["value"] == "escalated"]
        self.assertTrue(rare)
        self.assertTrue(all(r["index"] == "help_cases_status_opened" for r in rare))
        self.assertLess(max(r["execution_ms"] for r in rare), 1.0)


@unittest.skipUnless(os.environ.get("PG_BIN"), "set PG_BIN to a PostgreSQL bin directory to run the live probe")
class LiveProbeTests(unittest.TestCase):
    def test_live_plan_shapes_match_the_recording(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "live.json"
            subprocess.run([sys.executable, str(HERE / "plan_switch_probe.py"), "--bin", os.environ["PG_BIN"], "--json", str(out)],
                           check=True, capture_output=True, timeout=600)
            live = json.loads(out.read_text(encoding="utf-8"))
        for key, rows in RECORDED.items():
            if isinstance(rows, list):
                self.assertEqual(generic_flags(live[key]), generic_flags(rows), key)
                self.assertEqual([r["value"] for r in live[key]], [r["value"] for r in rows], key)


if __name__ == "__main__":
    unittest.main()
