"""Five checks of the recorded run and one live run if PG_DSN is set. Author: Sandeep Belgavi."""
import json
import os
import unittest
from pathlib import Path

RUN = json.loads((Path(__file__).parent / "measured_pg.json").read_text(encoding="utf-8"))
E = RUN["expressions"]


class JsonNullTest(unittest.TestCase):
    def test_one_null_clears_the_value(self):
        self.assertEqual([E[k] for k in ("jsonb_set with NULL", "|| with NULL", "- with NULL", "jsonb_set on an empty column")], ["SQL NULL"] * 4)

    def test_strict_functions(self):
        self.assertEqual([k for k, v in RUN["strict"].items() if not v], ["jsonb_build_object", "jsonb_set_lax"])

    def test_safe_forms(self):
        for k in ("jsonb_set with COALESCE", "|| with jsonb_build_object", "jsonb_set_lax, default"):
            self.assertEqual((E[k]["phone"], E[k]["name"]), (None, "Hansini"))
        self.assertNotIn("phone", E["jsonb_set_lax, delete_key"])

    def test_bulk(self):
        b = RUN["bulk"]
        self.assertEqual((b["jsonb_set"]["reported"], b["jsonb_set"]["documents lost"]), ("UPDATE 1000", 120))
        self.assertEqual((b["jsonb_set, column NOT NULL"]["reported"], b["jsonb_set, column NOT NULL"]["documents lost"]), ("error 23502", 0))

    def test_missing_parent_changes_nothing(self):
        self.assertNotIn("contact", E["jsonb_set, parent missing"])

    @unittest.skipUnless(os.environ.get("PG_DSN"), "PG_DSN is not set")
    def test_live(self):
        import psycopg

        import probe
        with psycopg.connect(os.environ["PG_DSN"], autocommit=True) as conn:
            now = probe.main(conn)
        self.assertEqual({k: v for k, v in now.items() if k != "server"}, {k: v for k, v in RUN.items() if k != "server"})


if __name__ == "__main__":
    unittest.main()
