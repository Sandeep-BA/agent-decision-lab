"""Tests for the identifier companion; the live test needs PG_DSN. Author: Sandeep Belgavi."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import names as n

HERE = Path(__file__).resolve().parent
BASE = "ix_customer_support_case_history_customer_id_opened_at_status_priority"


class NamesTest(unittest.TestCase):
    def setUp(self):
        self.doc = json.loads((HERE / "measured_pg.json").read_text(encoding="utf-8"))
        self.by = {s["step"]: s for s in self.doc["steps"]}

    def test_short_names_fit_and_differ(self):
        names = [f"{BASE}_{i}" for i in range(500)]
        short = [n.short_name(x) for x in names]
        self.assertEqual(len(set(short)), 500)
        self.assertTrue(all(len(x.encode()) <= 63 for x in short))
        self.assertEqual(len(n.collisions(names)), 1)
        self.assertEqual(n.short_name("ix_case_owner"), "ix_case_owner")

    def test_multibyte_names_are_cut_at_a_character(self):
        name = "kundenservice_fälle_nach_priorität_und_eröffnungsdatum_größe_überblick"
        self.assertEqual((len(name), len(name.encode()), len(n.server_name(name)), len(n.server_name(name).encode())), (70, 76, 58, 62))

    def test_recorded_index_is_skipped_without_an_error(self):
        self.assertEqual(self.by["second index, if not exists"]["result"], "CREATE INDEX")
        self.assertIn(["42P07", "NOTICE"], self.by["second index, if not exists"]["notices"])
        self.assertEqual(self.by["second index, notices off"]["notices"], [])
        self.assertEqual(self.by["second index, plain create"]["result"], "error 42P07")
        self.assertIn([n.server_name(BASE)], self.by["indexes that exist"]["result"])

    def test_recorded_partition_is_missing(self):
        self.assertEqual(self.by["row for December"]["result"], "error 23514")
        self.assertIn(["ev_default", 1], self.by["rows per partition"]["result"])

    def test_recorded_drop_hits_the_other_constraint(self):
        self.assertEqual(self.by["constraints left"]["result"], [[0]])

    @unittest.skipUnless(os.environ.get("PG_DSN"), "set PG_DSN to a disposable cluster to repeat the measurement")
    def test_live_run_matches_the_record(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "m.json"
            subprocess.run([sys.executable, str(HERE / "probe_pg.py"), str(out)], check=True, capture_output=True)
            self.assertEqual(json.loads(out.read_text(encoding="utf-8"))["steps"], self.doc["steps"])


if __name__ == "__main__":
    unittest.main()
