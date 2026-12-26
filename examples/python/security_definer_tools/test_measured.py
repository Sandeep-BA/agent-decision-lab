"""Check the recorded PostgreSQL run, and repeat it when PG_DSN is set. Author: Sandeep Belgavi."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load(path):
    return {s["step"]: s["result"] for s in json.loads(Path(path).read_text(encoding="utf-8"))["steps"]}


class MeasuredTest(unittest.TestCase):
    def setUp(self):
        self.r = load(HERE / "measured_pg.json")

    def test_execute_is_public_by_default(self):
        self.assertEqual(self.r["execute granted to PUBLIC by default"], "True")

    def test_table_grant_allows_what_the_policy_forbids(self):
        self.assertEqual(self.r["table agent: pay an unapproved case"], "UPDATE 1")
        self.assertEqual(self.r["table agent: raise the amount"], "UPDATE 1")

    def test_function_grant_allows_only_the_checked_action(self):
        self.assertIn("42501", self.r["function agent: update the table directly"])
        self.assertIn("42501", self.r["function agent: read the table directly"])
        self.assertEqual(self.r["function agent: pay the unapproved case"], "refused: case is open")
        self.assertEqual(self.r["function agent: pay the approved case"], "refunded")
        self.assertEqual(self.r["function agent: pay it again"], "refused: case is refunded")

    def test_temp_table_shadows_the_limit_unless_pg_temp_is_last(self):
        self.assertEqual(self.r["path = store, public: pay 900 again"], "refunded")
        self.assertEqual(self.r["no fixed path: pay 900 again"], "refunded")
        self.assertTrue(self.r["path = store, public, pg_temp: pay 900 again"].startswith("refused"))
        self.assertTrue(self.r["qualified name, no fixed path: pay 900 with the granted temp table"].startswith("refused"))

    @unittest.skipUnless(os.environ.get("PG_DSN"), "set PG_DSN to a disposable cluster to repeat the measurement")
    def test_live_run_matches_the_record(self):
        with tempfile.TemporaryDirectory() as d:
            subprocess.run([sys.executable, str(HERE / "probe_pg.py")], cwd=d, check=True, capture_output=True)
            self.assertEqual(load(Path(d) / "measured_pg.json"), self.r)


if __name__ == "__main__":
    unittest.main()
