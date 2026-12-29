"""What one NULL does to a JSON document in PostgreSQL. Author: Sandeep Belgavi.

Needs a disposable PostgreSQL database: PG_DSN="host=127.0.0.1 port=5432 user=demo dbname=postgres" python probe.py
Uses the schema jsonb_demo, which is dropped and created again.
"""
import json
import os

import psycopg

DOC = '{"name": "Hansini", "phone": "100", "address": {"city": "Pune"}}'
EXPRESSIONS = {
    "jsonb_set with NULL": "jsonb_set(doc, '{phone}', to_jsonb(NULL::text))",
    "jsonb_set with the JSON null": "jsonb_set(doc, '{phone}', 'null'::jsonb)",
    "jsonb_set with COALESCE": "jsonb_set(doc, '{phone}', COALESCE(to_jsonb(NULL::text), 'null'::jsonb))",
    "|| with NULL": "doc || NULL::jsonb",
    "|| with jsonb_build_object": "doc || jsonb_build_object('phone', NULL::text)",
    "- with NULL": "doc - NULL::text",
    "jsonb_set with a NULL in the path": "jsonb_set(doc, ARRAY['address', NULL], '\"x\"'::jsonb)",
    "jsonb_set_lax, default": "jsonb_set_lax(doc, '{phone}', NULL)",
    "jsonb_set_lax, delete_key": "jsonb_set_lax(doc, '{phone}', NULL, true, 'delete_key')",
    "jsonb_set_lax, return_target": "jsonb_set_lax(doc, '{phone}', NULL, true, 'return_target')",
    "jsonb_set_lax, raise_exception": "jsonb_set_lax(doc, '{phone}', NULL, true, 'raise_exception')",
    "jsonb_set, parent missing": "jsonb_set(doc, '{contact,mail}', '\"x\"'::jsonb)",
    "jsonb_set on an empty column": "jsonb_set(NULL::jsonb, '{phone}', '\"200\"'::jsonb)",
    "COALESCE on an empty column": "jsonb_set(COALESCE(NULL::jsonb, '{}'), '{phone}', '\"200\"'::jsonb)",
}


def evaluate(conn, expression):
    try:
        with conn.transaction():
            row = conn.execute(f"SELECT r IS NULL, r::text FROM (SELECT {expression} AS r FROM (SELECT %s::jsonb AS doc) d) x", (DOC,)).fetchone()
        return "SQL NULL" if row[0] else json.loads(row[1])
    except psycopg.Error as e:
        return f"error {e.sqlstate}: {e.diag.message_primary}"


def fresh(conn, not_null):
    conn.execute("DROP SCHEMA IF EXISTS jsonb_demo CASCADE")
    conn.execute("CREATE SCHEMA jsonb_demo")
    conn.execute(f"CREATE TABLE jsonb_demo.customer (id int PRIMARY KEY, doc jsonb {'NOT NULL' if not_null else ''})")
    conn.execute("INSERT INTO jsonb_demo.customer SELECT g, jsonb_build_object('name', 'Reader ' || g, 'phone', (1000 + g)::text) FROM generate_series(1, 1000) g")
    # The feed has a row for every customer, and 120 of them have no phone number.
    conn.execute("CREATE TABLE jsonb_demo.feed AS SELECT g AS id, CASE WHEN g % 25 < 3 THEN NULL ELSE (5000 + g)::text END AS phone FROM generate_series(1, 1000) g")


UPDATES = {
    "jsonb_set": "UPDATE jsonb_demo.customer c SET doc = jsonb_set(doc, '{phone}', to_jsonb(f.phone)) FROM jsonb_demo.feed f WHERE f.id = c.id",
    "jsonb_build_object": "UPDATE jsonb_demo.customer c SET doc = doc || jsonb_build_object('phone', f.phone) FROM jsonb_demo.feed f WHERE f.id = c.id",
    "skip rows without a phone": "UPDATE jsonb_demo.customer c SET doc = jsonb_set(doc, '{phone}', to_jsonb(f.phone)) FROM jsonb_demo.feed f WHERE f.id = c.id AND f.phone IS NOT NULL",
}


def bulk(conn, sql, not_null):
    fresh(conn, not_null)
    try:
        with conn.transaction():
            tag = conn.execute(sql).statusmessage
    except psycopg.Error as e:
        tag = f"error {e.sqlstate}"
    lost, null_phone, old_phone = conn.execute("""SELECT count(*) FILTER (WHERE doc IS NULL), count(*) FILTER (WHERE doc->'phone' = 'null'::jsonb),
        count(*) FILTER (WHERE doc->>'phone' = (1000 + id)::text) FROM jsonb_demo.customer""").fetchone()
    return {"reported": tag, "documents lost": lost, "phone is JSON null": null_phone, "old phone kept": old_phone}


def strictness(conn):
    rows = conn.execute("""SELECT proname, bool_and(proisstrict) FROM pg_proc WHERE pronamespace = 'pg_catalog'::regnamespace
        AND proname IN ('jsonb_set', 'jsonb_set_lax', 'jsonb_insert', 'jsonb_concat', 'to_jsonb', 'jsonb_build_object', 'jsonb_strip_nulls') GROUP BY 1 ORDER BY 1""")
    return {n: s for n, s in rows}


def main(conn):
    out = {"server": conn.execute("SHOW server_version").fetchone()[0].split()[0], "strict": strictness(conn), "expressions": {k: evaluate(conn, e) for k, e in EXPRESSIONS.items()}, "bulk": {}}
    for name, sql in UPDATES.items():
        out["bulk"][name] = bulk(conn, sql, False)
    out["bulk"]["jsonb_set, column NOT NULL"] = bulk(conn, UPDATES["jsonb_set"], True)
    out["reading"] = {n: conn.execute(q).fetchone()[0] for n, q in {
        "'null'::jsonb IS NULL": "SELECT 'null'::jsonb IS NULL",
        "->> of a JSON null IS NULL": "SELECT '{\"phone\": null}'::jsonb ->> 'phone' IS NULL",
        "-> of a JSON null IS NULL": "SELECT '{\"phone\": null}'::jsonb -> 'phone' IS NULL",
        "-> of a missing key IS NULL": "SELECT '{}'::jsonb -> 'phone' IS NULL",
        "key phone exists when JSON null": "SELECT '{\"phone\": null}'::jsonb ? 'phone'",
    }.items()}
    conn.execute("DROP SCHEMA jsonb_demo CASCADE")
    return out


if __name__ == "__main__":
    with psycopg.connect(os.environ["PG_DSN"], autocommit=True) as c:
        print(json.dumps(main(c), indent=1))
