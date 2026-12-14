"""Watch a PostgreSQL prepared statement switch from custom to generic plans.

Author: Sandeep Belgavi. Companion to "PostgreSQL Prepared Statements Switch to a
Generic Plan After Five Runs" on aicassindra.com.

Creates a throwaway cluster with initdb in a temporary directory, loads a skewed
synthetic table of book-store help-desk cases, and runs one prepared statement
under the three plan_cache_mode settings. For each execution it records the plan
node, whether the plan was generic, the rows returned and the counters in
pg_prepared_statements. Nothing outside the temporary directory is touched.

Usage: python plan_switch_probe.py --bin <dir with initdb.exe/pg_ctl.exe> [--json out.json]
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import socket
import subprocess
import tempfile
import time
from pathlib import Path

import psycopg

ROWS = 200_000
RARE = 20  # rows with status 'escalated'; every other row is 'closed' or 'open'


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def start_cluster(bindir: Path, root: Path, port: int) -> Path:
    data = root / "data"
    devnull = subprocess.DEVNULL
    subprocess.run([str(bindir / "initdb"), "-D", str(data), "-U", "probe", "-A", "trust", "--no-sync", "-E", "UTF8"],
                   check=True, stdin=devnull, stdout=devnull, stderr=devnull)
    subprocess.run([str(bindir / "pg_ctl"), "-D", str(data), "-o", f"-p {port} -c listen_addresses=127.0.0.1",
                    "-l", str(root / "log.txt"), "-w", "start"], check=True, stdin=devnull, stdout=devnull, stderr=devnull)
    return data


def stop_cluster(bindir: Path, data: Path) -> None:
    devnull = subprocess.DEVNULL
    subprocess.run([str(bindir / "pg_ctl"), "-D", str(data), "-m", "fast", "-w", "stop"],
                   stdin=devnull, stdout=devnull, stderr=devnull)


def load(conn: psycopg.Connection) -> None:
    conn.execute("CREATE TABLE help_cases (case_id int PRIMARY KEY, status text NOT NULL, opened_on date NOT NULL)")
    # Deterministic skew: 20 recent escalated rows; of the rest, every tenth is open and the others closed.
    conn.execute(
        """INSERT INTO help_cases
           SELECT g,
                  CASE WHEN g <= %s THEN 'escalated' WHEN g %% 10 = 0 THEN 'open' ELSE 'closed' END,
                  CASE WHEN g <= %s THEN DATE '2026-12-10' ELSE DATE '2026-01-01' + (g %% 300) END
           FROM generate_series(1, %s) g""",
        (RARE, RARE, ROWS),
    )
    conn.execute("CREATE INDEX help_cases_status ON help_cases (status)")
    conn.execute("CREATE INDEX help_cases_opened ON help_cases (opened_on)")
    conn.execute("ANALYZE help_cases")


def plan_of(conn: psycopg.Connection, value: str) -> dict:
    rows = conn.execute(f"EXPLAIN (FORMAT JSON, ANALYZE, TIMING OFF, SUMMARY ON) EXECUTE by_status('{value}')").fetchone()[0]
    exec_ms = rows[0].get("Execution Time")
    plan = rows[0]["Plan"]
    node = plan
    shape = [plan["Node Type"]]
    while node.get("Plans") and node["Node Type"] in ("Aggregate", "Limit", "Sort", "Incremental Sort"):
        node = node["Plans"][0]
        shape.append(node["Node Type"] + (" on " + node["Index Name"] if node.get("Index Name") else ""))
    text = json.dumps(plan)
    return {
        "value": value,
        "scan": node["Node Type"],
        "shape": " > ".join(shape),
        "index": node.get("Index Name"),
        "generic": "$1" in text,
        "rows": node.get("Actual Rows"),
        "execution_ms": exec_ms,
        "estimated_rows": node.get("Plan Rows"),
    }


def counters(conn: psycopg.Connection) -> tuple[int, int]:
    g, c = conn.execute(
        "SELECT generic_plans, custom_plans FROM pg_prepared_statements WHERE name = 'by_status'"
    ).fetchone()
    return int(g), int(c)


COUNT_SQL = "SELECT count(*) FROM help_cases WHERE status = $1"
RECENT_SQL = "SELECT case_id FROM help_cases WHERE status = $1 ORDER BY opened_on LIMIT 10"


def scenario(conn: psycopg.Connection, mode: str, sequence: list[str], sql: str = COUNT_SQL) -> list[dict]:
    conn.execute(f"SET plan_cache_mode = {mode}")
    conn.execute("SET max_parallel_workers_per_gather = 0")  # keep plan shapes stable across machines
    conn.execute("DEALLOCATE ALL")
    conn.execute("PREPARE by_status(text) AS " + sql)
    out = []
    for i, value in enumerate(sequence, 1):
        row = plan_of(conn, value)
        row["execution"] = i
        row["generic_plans"], row["custom_plans"] = counters(conn)
        out.append(row)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--bin", required=True, help="directory holding initdb and pg_ctl")
    ap.add_argument("--json", help="write the result to this file")
    args = ap.parse_args()
    bindir = Path(args.bin)
    root = Path(tempfile.mkdtemp(prefix="plan-switch-"))
    port = free_port()
    data = start_cluster(bindir, root, port)
    try:
        with psycopg.connect(host="127.0.0.1", port=port, user="probe", dbname="postgres", autocommit=True, prepare_threshold=None) as conn:
            version = conn.execute("SHOW server_version").fetchone()[0]
            load(conn)
            common_first = ["closed"] * 5 + ["escalated"] * 3 + ["closed"] * 2
            rare_first = ["escalated"] * 5 + ["closed"] * 3
            result = {
                "server_version": version,
                "rows": ROWS,
                "escalated_rows": RARE,
                "auto_common_first": scenario(conn, "auto", common_first),
                "auto_rare_first": scenario(conn, "auto", rare_first),
                "force_custom_common_first": scenario(conn, "force_custom_plan", common_first),
                "force_generic_rare_first": scenario(conn, "force_generic_plan", rare_first),
                "limit_auto_common_first": scenario(conn, "auto", common_first, RECENT_SQL),
                "limit_auto_rare_first": scenario(conn, "auto", rare_first, RECENT_SQL),
                "limit_force_custom_common_first": scenario(conn, "force_custom_plan", common_first, RECENT_SQL),
            }
            # Last: one composite index that serves every status in date order.
            conn.execute("CREATE INDEX help_cases_status_opened ON help_cases (status, opened_on)")
            conn.execute("ANALYZE help_cases")
            result["limit_auto_common_first_composite"] = scenario(conn, "auto", common_first, RECENT_SQL)
    finally:
        stop_cluster(bindir, data)
        time.sleep(0.5)
        shutil.rmtree(root, ignore_errors=True)
    for name, rows in result.items():
        if not isinstance(rows, list):
            print(f"{name}: {rows}")
            continue
        print(name)
        for r in rows:
            print(f"  #{r['execution']} {r['value']:<9} {r['shape']:<48} generic={str(r['generic']):<5} "
                  f"rows={r['rows']} est={r['estimated_rows']} ms={r['execution_ms']:.2f} counters(generic,custom)=({r['generic_plans']},{r['custom_plans']})")
    if args.json:
        Path(args.json).write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
