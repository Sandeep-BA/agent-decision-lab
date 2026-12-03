"""Author: Sandeep Belgavi. Offline checks of the plan parser and recorded run; live checks only when PGDSN is set."""
import json
import os
import unittest
from pathlib import Path

import example

HERE = Path(__file__).parent
RECORDED = json.loads((HERE / "recorded-pg18.4.json").read_text(encoding="utf-8"))


class Offline(unittest.TestCase):
    def test_parse_plan(self):
        plan = ["Delete on orders (actual time=3.1..3.1 rows=0 loops=1)",
                "  ->  Index Scan using orders_pkey on orders (actual time=0.02..0.1 rows=200 loops=1)",
                "Planning Time: 0.2 ms",
                "Trigger for constraint order_lines_order_id_fkey: time=16906.068 calls=200",
                "Execution Time: 16907.132 ms"]
        got = example.parse_plan(plan)
        self.assertEqual((got["trigger_ms"], got["calls"], got["execution_ms"]), (16906.068, 200, 16907.132))
        with self.assertRaises(ValueError):
            example.parse_plan(["Execution Time: 1.0 ms"])

    def test_recorded_run_shape(self):
        # PostgreSQL 18.4, three runs each: one trigger call per deleted parent, and the index removes the per-call scan.
        self.assertEqual(RECORDED["server_version"], "18.4")
        without = [r for r in RECORDED["runs"] if not r["child_index"]]
        with_ = [r for r in RECORDED["runs"] if r["child_index"]]
        self.assertEqual(len(without), 3)
        self.assertTrue(all(r["calls"] == 200 for r in RECORDED["runs"]))
        self.assertGreater(min(r["trigger_ms"] for r in without), 100 * max(r["trigger_ms"] for r in with_))

    def test_query_requires_leading_columns(self):
        self.assertIn("[1:cardinality(c.conkey)] @> c.conkey", example.UNINDEXED_FK_SQL)


@unittest.skipUnless(os.environ.get("PGDSN"), "set PGDSN to a scratch database to run live checks")
class Live(unittest.TestCase):
    def test_index_removes_trigger_scan(self):
        import psycopg
        with psycopg.connect(os.environ["PGDSN"], autocommit=True) as c:
            slow, fast = example.measure(c, False), example.measure(c, True)
            c.execute("DROP TABLE IF EXISTS order_lines, orders")
        self.assertEqual((slow["calls"], fast["calls"]), (200, 200))
        self.assertGreater(slow["trigger_ms"], 10 * fast["trigger_ms"])


if __name__ == "__main__":
    unittest.main()
