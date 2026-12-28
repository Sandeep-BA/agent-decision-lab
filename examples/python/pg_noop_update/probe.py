"""What an UPDATE that changes nothing costs in PostgreSQL. Author: Sandeep Belgavi.

Needs a disposable PostgreSQL database: PG_DSN="host=127.0.0.1 port=5432 user=demo dbname=postgres" python probe.py
Uses the schema noop_demo, which is dropped and created again.
"""
import json
import os

import psycopg

ROWS, CHANGED = 100_000, 1_000


def fresh(conn, trigger=False, index=False, fillfactor=100):
    conn.execute("DROP SCHEMA IF EXISTS noop_demo CASCADE")
    conn.execute("CREATE SCHEMA noop_demo")
    conn.execute(f"CREATE TABLE noop_demo.books (id int PRIMARY KEY, shelf text NOT NULL, title text NOT NULL, synced_at timestamptz) WITH (autovacuum_enabled = off, fillfactor = {fillfactor})")
    if index:
        conn.execute("CREATE INDEX ON noop_demo.books (shelf)")
    conn.execute(f"INSERT INTO noop_demo.books SELECT g, 'A' || g % 50, 'Title ' || g, '2026-12-01' FROM generate_series(1, {ROWS}) g")
    # Tonight's feed: every book, but only the first CHANGED ones moved to another shelf.
    conn.execute(f"CREATE TABLE noop_demo.feed AS SELECT id, CASE WHEN id <= {CHANGED} THEN 'B1' ELSE shelf END AS shelf, title FROM noop_demo.books")
    if trigger:
        conn.execute("CREATE TRIGGER z_skip_same BEFORE UPDATE ON noop_demo.books FOR EACH ROW EXECUTE FUNCTION suppress_redundant_updates_trigger()")
    conn.execute("VACUUM ANALYZE noop_demo.books, noop_demo.feed")
    conn.execute("CHECKPOINT")


def measure(conn, sql, **kw):
    fresh(conn, **kw)
    size = lambda: conn.execute("SELECT pg_table_size('noop_demo.books'), pg_indexes_size('noop_demo.books')").fetchone()
    s0, lsn = size(), conn.execute("SELECT pg_current_wal_insert_lsn()").fetchone()[0]
    xmin0 = conn.execute("SELECT xmin::text FROM noop_demo.books WHERE id = 90000").fetchone()[0]
    cur = conn.execute(sql)
    wal = conn.execute("SELECT pg_wal_lsn_diff(pg_current_wal_insert_lsn(), %s)", (lsn,)).fetchone()[0]
    s1 = size()
    conn.execute("SELECT pg_stat_force_next_flush()")
    upd, hot = conn.execute("SELECT n_tup_upd, n_tup_hot_upd FROM pg_stat_user_tables WHERE relid = 'noop_demo.books'::regclass").fetchone()
    return {"reported": cur.statusmessage, "wal_mb": round(float(wal) / 1e6, 2), "table_mb": [round(s0[0] / 1e6, 2), round(s1[0] / 1e6, 2)],
            "index_mb": [round(s0[1] / 1e6, 2), round(s1[1] / 1e6, 2)], "updated": upd, "hot": hot,
            "unchanged row rewritten": conn.execute("SELECT xmin::text FROM noop_demo.books WHERE id = 90000").fetchone()[0] != xmin0}


SYNC = "UPDATE noop_demo.books b SET shelf = f.shelf, title = f.title FROM noop_demo.feed f WHERE f.id = b.id"
GUARD = " AND (b.shelf, b.title) IS DISTINCT FROM (f.shelf, f.title)"
STAMPED = SYNC.replace("SET ", "SET synced_at = now(), ")
UPSERT = """INSERT INTO noop_demo.books AS b (id, shelf, title) SELECT id, shelf, title FROM noop_demo.feed
ON CONFLICT (id) DO UPDATE SET shelf = excluded.shelf, title = excluded.title"""
UPSERT_GUARD = " WHERE (b.shelf, b.title) IS DISTINCT FROM (excluded.shelf, excluded.title)"


def main(dsn):
    with psycopg.connect(dsn, autocommit=True) as conn:
        out = {"server": conn.execute("SHOW server_version").fetchone()[0], "rows": ROWS, "really changed": CHANGED}
        out["update"] = measure(conn, SYNC)
        out["update, index on shelf"] = measure(conn, SYNC, index=True)
        out["update, fillfactor 50"] = measure(conn, SYNC, fillfactor=50)
        out["update with guard"] = measure(conn, SYNC + GUARD)
        out["update, skip trigger"] = measure(conn, SYNC, trigger=True)
        out["update sets synced_at, skip trigger"] = measure(conn, STAMPED, trigger=True)
        out["upsert"] = measure(conn, UPSERT)
        out["upsert with guard"] = measure(conn, UPSERT + UPSERT_GUARD)
        fresh(conn)
        one = "INSERT INTO noop_demo.books AS b (id, shelf, title) VALUES (%s, %s, %s) ON CONFLICT (id) DO UPDATE SET shelf = excluded.shelf, title = excluded.title" + UPSERT_GUARD + " RETURNING id"
        out["guarded upsert returning, unchanged"] = [list(r) for r in conn.execute(one, (5000, "A0", "Title 5000"))]
        out["guarded upsert returning, changed"] = [list(r) for r in conn.execute(one, (5000, "B7", "Title 5000"))]
        conn.execute("DROP SCHEMA noop_demo CASCADE")
    return out


if __name__ == "__main__":
    print(json.dumps(main(os.environ["PG_DSN"]), indent=1))
