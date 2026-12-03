"""Measure what an unindexed foreign key costs a parent DELETE on PostgreSQL, and find unindexed foreign keys.

Author: Sandeep Belgavi. Original teaching example. Creates synthetic book-store tables (orders and
order_lines, ON DELETE CASCADE) in the database named by PGDSN, deletes 200 orders inside a transaction
with EXPLAIN ANALYZE, reads the "Trigger for constraint" line, and rolls back. Run it only against a
scratch database: it drops and recreates the two tables.
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent

UNINDEXED_FK_SQL = """
SELECT c.conrelid::regclass AS child_table,
       c.conname           AS constraint_name,
       pg_get_constraintdef(c.oid) AS definition
FROM pg_constraint c
WHERE c.contype = 'f'
  AND NOT EXISTS (
    SELECT 1 FROM pg_index i
    WHERE i.indrelid = c.conrelid
      AND (string_to_array(i.indkey::text, ' ')::int2[])[1:cardinality(c.conkey)] @> c.conkey
  )
ORDER BY 1, 2
"""


def parse_plan(lines):
    """Pull trigger time, trigger calls and total execution time out of EXPLAIN ANALYZE text."""
    text = "\n".join(lines)
    trig = next((l.strip() for l in lines if l.strip().startswith("Trigger for constraint")), "")
    if not trig:
        raise ValueError("no foreign key trigger line in the plan")
    return {"trigger_line": trig,
            "trigger_ms": float(re.search(r"time=([\d.]+)", trig)[1]),
            "calls": int(re.search(r"calls=(\d+)", trig)[1]),
            "execution_ms": float(re.search(r"Execution Time: ([\d.]+) ms", text)[1])}


def setup(c, with_index, orders=20000, lines=400000):
    c.execute("DROP TABLE IF EXISTS order_lines, orders")
    c.execute("CREATE TABLE orders (order_id bigint PRIMARY KEY, customer text NOT NULL)")
    c.execute("CREATE TABLE order_lines (line_id bigint PRIMARY KEY, "
              "order_id bigint NOT NULL REFERENCES orders ON DELETE CASCADE, isbn text NOT NULL)")
    c.execute("INSERT INTO orders SELECT g, 'synthetic' FROM generate_series(1, %s) g", (orders,))
    c.execute("INSERT INTO order_lines SELECT g, 1 + (g %% %s), 'ISBN-' || g FROM generate_series(1, %s) g", (orders, lines))
    if with_index:
        c.execute("CREATE INDEX order_lines_order_id_idx ON order_lines (order_id)")
    c.execute("ANALYZE orders")
    c.execute("ANALYZE order_lines")


def measure(c, with_index):
    setup(c, with_index)
    c.execute("BEGIN")
    plan = [r[0] for r in c.execute("EXPLAIN (ANALYZE, COSTS OFF, TIMING ON) DELETE FROM orders WHERE order_id BETWEEN 1 AND 200")]
    c.execute("ROLLBACK")
    return dict(parse_plan(plan), child_index=with_index)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--find-only", action="store_true", help="only list unindexed foreign keys in PGDSN's database")
    a = ap.parse_args(argv)
    dsn = os.environ.get("PGDSN")
    if not dsn:
        print("Set PGDSN to a scratch database, for example: host=localhost port=5432 user=postgres dbname=scratch", file=sys.stderr)
        return 2
    import psycopg  # imported here so the offline tests run without the driver
    with psycopg.connect(dsn, autocommit=True) as c:
        if a.find_only:
            for row in c.execute(UNINDEXED_FK_SQL):
                print(" | ".join(map(str, row)))
            return 0
        out = {"server_version": c.execute("SHOW server_version").fetchone()[0], "parents_deleted": 200,
               "children_per_parent": 20, "child_rows": 400000,
               "runs": [measure(c, idx) for _ in range(a.runs) for idx in (False, True)]}
        c.execute("DROP TABLE IF EXISTS order_lines, orders")
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
