"""UPDATE ... FROM with several matching source rows, on PostgreSQL. Author: Sandeep Belgavi.

Creates the schema `match_demo` in a disposable database and drops it at the end.

    DATABASE_URL=postgresql://postgres@127.0.0.1:54322/postgres python matches.py
"""
from __future__ import annotations

import os

import psycopg

URL = os.environ.get("DATABASE_URL", "postgresql://postgres@127.0.0.1:54322/postgres")

SETUP = """
DROP SCHEMA IF EXISTS match_demo CASCADE;
CREATE SCHEMA match_demo;
SET search_path = match_demo;
CREATE TABLE cases (case_id int PRIMARY KEY, last_note text);
CREATE TABLE notes (note_id int PRIMARY KEY, case_id int NOT NULL, written_at timestamptz NOT NULL, body text NOT NULL);
INSERT INTO cases SELECT n, NULL FROM generate_series(1, 3) n;
"""
NOTES = [
    (1, 1, "2026-12-01 09:00+00", "opened"),
    (2, 1, "2026-12-02 09:00+00", "photo received"),
    (3, 1, "2026-12-03 09:00+00", "replacement sent"),
    (4, 2, "2026-12-01 10:00+00", "opened"),
]
JOIN = "UPDATE cases c SET last_note = n.body FROM notes n WHERE n.case_id = c.case_id"
LATEST = """UPDATE cases c SET last_note = n.body
  FROM (SELECT DISTINCT ON (case_id) case_id, body FROM notes ORDER BY case_id, written_at DESC, note_id DESC) n
 WHERE n.case_id = c.case_id"""
SUBQUERY = """UPDATE cases c SET last_note =
  (SELECT body FROM notes n WHERE n.case_id = c.case_id ORDER BY written_at DESC, note_id DESC LIMIT 1)"""
MERGE = "MERGE INTO cases c USING notes n ON n.case_id = c.case_id WHEN MATCHED THEN UPDATE SET last_note = n.body"
SCALAR = "UPDATE cases c SET last_note = (SELECT body FROM notes n WHERE n.case_id = c.case_id)"
PRECHECK = "SELECT case_id, count(*) FROM notes GROUP BY case_id HAVING count(*) > 1 ORDER BY case_id"
PLANS = {
    "nested loop": "SET LOCAL enable_hashjoin = off; SET LOCAL enable_mergejoin = off; SET LOCAL enable_nestloop = on",
    "nested loop, index": "SET LOCAL enable_hashjoin = off; SET LOCAL enable_mergejoin = off; SET LOCAL enable_seqscan = off; SET LOCAL enable_bitmapscan = off",
    "hash join": "SET LOCAL enable_hashjoin = on; SET LOCAL enable_mergejoin = off; SET LOCAL enable_nestloop = off",
    "merge join": "SET LOCAL enable_hashjoin = off; SET LOCAL enable_mergejoin = on; SET LOCAL enable_nestloop = off",
}


def connect():
    db = psycopg.connect(URL, autocommit=True, connect_timeout=5)
    db.execute(SETUP)
    return db


def load(db, order: list[int]) -> None:
    """Insert the same four notes in a chosen physical order."""
    db.execute("TRUNCATE notes")
    for i in order:
        db.execute("INSERT INTO notes VALUES (%s, %s, %s, %s)", NOTES[i - 1])


def run(db, sql: str, plan: str | None = None) -> dict:
    """Run one statement in a transaction, read the result and roll back."""
    with db.transaction(force_rollback=True):
        if plan:
            db.execute(PLANS[plan])
        try:
            with db.transaction():
                rows = db.execute(sql).rowcount
        except psycopg.Error as e:
            return {"error": e.sqlstate, "message": e.diag.message_primary}
        return {"rows": rows, "values": [r[0] for r in db.execute("SELECT last_note FROM cases ORDER BY case_id")]}


def main() -> None:
    db = connect()
    try:
        print("PostgreSQL", db.info.parameter_status("server_version"))
        for label, order in (("oldest first", [1, 2, 3, 4]), ("newest first", [3, 2, 1, 4]), ("middle first", [2, 1, 3, 4])):
            load(db, order)
            print(f"physical order: {label}")
            for plan in ("nested loop", "hash join", "merge join"):
                print(f"  {plan:12}", run(db, JOIN, plan))
        load(db, [1, 2, 3, 4])
        db.execute("CREATE INDEX notes_latest ON notes (case_id, written_at DESC)")
        print("oldest first, with an index on (case_id, written_at DESC)")
        for plan in ("nested loop, index", "hash join"):
            print(f"  {plan:18}", run(db, JOIN, plan))
        db.execute("DROP INDEX notes_latest")
        for label, sql in (("latest per case", LATEST), ("correlated, LIMIT 1", SUBQUERY), ("MERGE", MERGE), ("scalar subquery", SCALAR)):
            print(f"{label:20}", run(db, sql))
        print("pre-check           ", db.execute(PRECHECK).fetchall())
        try:
            db.execute("CREATE UNIQUE INDEX one_note_per_case ON notes (case_id)")
        except psycopg.Error as e:
            print("unique index        ", e.sqlstate, e.diag.message_detail)
    finally:
        db.execute("DROP SCHEMA match_demo CASCADE")
        db.close()


if __name__ == "__main__":
    main()
