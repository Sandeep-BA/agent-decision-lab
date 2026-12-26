"""Check the recorded PostgreSQL run, and repeat it when PG_DSN is set. Author: Sandeep Belgavi."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
FAILS = {"filter comes from a join", "expensive filter, cheap cast", "CASE around an aggregate"}


class MeasuredTest(unittest.TestCase):
    def setUp(self):
        self.d = json.loads((HERE / "measured_pg.json").read_text(encoding="utf-8"))

    def test_which_queries_fail_on_the_cast(self):
        self.assertEqual({k for k, v in self.d["results"].items() if "22P02" in v}, FAILS)

    def test_queries_that_count_agree(self):
        counts = {k: v for k, v in self.d["results"].items() if v.startswith("ok ") and k != "aggregate with FILTER"}
        self.assertEqual(set(counts.values()), {"ok 588"})

    def test_constant_branch_is_evaluated_at_plan_time(self):
        self.assertIn("22012", self.d["results"]["CASE with a constant bad branch"])

    def test_join_plan_pushes_the_cast_to_the_scan(self):
        plan = "\n".join(self.d["plans"]["filter comes from a join"])
        self.assertIn("(val)::integer > 450", plan)
        self.assertLess(plan.index("Seq Scan on attr"), plan.index("(val)::integer > 450"))

    @unittest.skipUnless(os.environ.get("PG_DSN"), "set PG_DSN to a disposable cluster to repeat the measurement")
    def test_live_run_matches_the_record(self):
        with tempfile.TemporaryDirectory() as d:
            subprocess.run([sys.executable, str(HERE / "probe_pg.py")], cwd=d, check=True, capture_output=True)
            self.assertEqual(json.loads((Path(d) / "measured_pg.json").read_text(encoding="utf-8"))["results"], self.d["results"])


if __name__ == "__main__":
    unittest.main()
