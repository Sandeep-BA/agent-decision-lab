"""Case-insensitive keys in PostgreSQL: nondeterministic ICU collations, lower() and citext, measured.

Author: Sandeep Belgavi. Original teaching example for aicassindra.com.

Needs a disposable PostgreSQL 16 or newer with ICU (18 for the LIKE row). The script creates its own
schema `ci_demo`, fills it with synthetic help-desk data for Belgavi's Book Store and drops it at the end.

    DATABASE_URL=postgresql://postgres@127.0.0.1:54321/postgres python keys.py
"""
import json
import os
import sys

import psycopg

URL = os.environ.get("DATABASE_URL", "postgresql://postgres@127.0.0.1:54321/postgres")

SETUP = """
DROP SCHEMA IF EXISTS ci_demo CASCADE;
CREATE SCHEMA ci_demo;
SET search_path = ci_demo;
CREATE COLLATION ci (provider = icu, locale = 'und-u-ks-level2', deterministic = false);
CREATE COLLATION ci_ai (provider = icu, locale = 'und-u-ks-level1', deterministic = false);
CREATE TABLE login_exact (email text PRIMARY KEY);
CREATE TABLE login_ci (email text COLLATE ci PRIMARY KEY);
CREATE TABLE login_ci_ai (email text COLLATE ci_ai PRIMARY KEY);
CREATE TABLE login_lower (email text NOT NULL);
CREATE UNIQUE INDEX login_lower_key ON login_lower (lower(email));
CREATE TABLE session_ci (session_key text COLLATE ci PRIMARY KEY, owner text NOT NULL);
"""

PAIRS = [
    ("case", "geetha@example.org", "Geetha@Example.org"),
    ("accent", "jose@example.org", "josé@example.org"),
    ("composed vs decomposed", "jos\u00e9@example.org", "jose\u0301@example.org"),
    ("sharp s", "strasse@example.org", "straße@example.org"),
    ("trailing space", "dinky@example.org", "dinky@example.org "),
]


def second_insert(cur, table, first, second):
    cur.execute(f"DELETE FROM {table}")
    cur.execute(f"INSERT INTO {table} VALUES (%s)", (first,))
    try:
        cur.execute(f"INSERT INTO {table} VALUES (%s)", (second,))
        return "both kept"
    except psycopg.errors.UniqueViolation:
        return "duplicate"


def run(conn):
    cur = conn.cursor()
    cur.execute(SETUP)
    has_citext = True
    try:
        cur.execute("CREATE EXTENSION IF NOT EXISTS citext SCHEMA ci_demo")
        cur.execute("CREATE TABLE login_citext (email citext PRIMARY KEY)")
    except psycopg.Error:
        has_citext = False
    tables = ["login_exact", "login_lower", "login_ci", "login_ci_ai"] + (["login_citext"] if has_citext else [])
    out = {"server": cur.execute("SHOW server_version").fetchone()[0], "uniqueness": {}}
    for name, a, b in PAIRS:
        out["uniqueness"][name] = {t: second_insert(cur, t, a, b) for t in tables}

    # Opaque keys: a case-insensitive column merges two sessions that the application treats as different.
    cur.execute("INSERT INTO session_ci VALUES ('sess-Ab12', 'Geetha')")
    row = cur.execute("SELECT owner FROM session_ci WHERE session_key = 'sess-aB12'").fetchone()
    out["opaque_key_lookup"] = row[0] if row else None

    # Which spelling survives GROUP BY and DISTINCT, and what LIKE does under the collation.
    cur.execute("CREATE TABLE ci_demo.tag (name text COLLATE ci)")
    cur.executemany("INSERT INTO ci_demo.tag VALUES (%s)", [("Returns",), ("RETURNS",), ("returns",)])
    out["distinct"] = [r[0] for r in cur.execute("SELECT DISTINCT name FROM ci_demo.tag")]
    out["group_count"] = cur.execute("SELECT count(*) FROM ci_demo.tag GROUP BY name").fetchone()[0]
    try:
        out["like"] = cur.execute("SELECT 'GEETHA@EXAMPLE.ORG' COLLATE ci LIKE 'geetha%'").fetchone()[0]
    except psycopg.Error as e:
        out["like"] = type(e).__name__
    out["equal_case"] = cur.execute("SELECT 'A' COLLATE ci = 'a'").fetchone()[0]

    # Plans on 50,000 rows: equality uses the primary key index; a LIKE prefix does not.
    cur.execute("INSERT INTO login_ci SELECT 'reader' || g || '@example.org' FROM generate_series(1, 50000) g")
    cur.execute("ANALYZE login_ci")
    plan = lambda q: " ".join(r[0] for r in cur.execute("EXPLAIN (COSTS OFF) " + q))
    out["plan_equal"] = plan("SELECT * FROM login_ci WHERE email = 'READER77@EXAMPLE.ORG'")
    out["plan_like"] = plan("SELECT * FROM login_ci WHERE email LIKE 'READER77%'")
    out["found_equal"] = cur.execute("SELECT email FROM login_ci WHERE email = 'READER77@EXAMPLE.ORG'").fetchone()[0]
    cur.execute("DROP SCHEMA ci_demo CASCADE")
    return out


def main():
    with psycopg.connect(URL, autocommit=True) as conn:
        out = run(conn)
    if "--json" in sys.argv:
        print(json.dumps(out, indent=1, ensure_ascii=False))
        return
    print("PostgreSQL", out["server"])
    cols = list(next(iter(out["uniqueness"].values())))
    print(f"{'second spelling':<24}" + "".join(f"{c:<14}" for c in cols))
    for name, row in out["uniqueness"].items():
        print(f"{name:<24}" + "".join(f"{row[c]:<14}" for c in cols))
    print("session 'sess-aB12' finds owner of 'sess-Ab12':", out["opaque_key_lookup"])
    print("DISTINCT over Returns/RETURNS/returns:", out["distinct"], "group size", out["group_count"])
    print("LIKE under the collation:", out["like"])
    print("plan, equality:", out["plan_equal"])
    print("plan, LIKE prefix:", out["plan_like"])


if __name__ == "__main__":
    main()
