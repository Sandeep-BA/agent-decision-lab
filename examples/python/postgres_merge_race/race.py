"""Probe: MERGE versus INSERT ON CONFLICT when two sessions insert the same new key.
Author: Sandeep Belgavi. Set PG_DSN to a disposable PostgreSQL 15+ server; the table book_stock is dropped and recreated."""
import json, os, threading, time
import psycopg

DSN = os.environ["PG_DSN"]
STATEMENTS = {
 "merge": "MERGE INTO book_stock AS s USING (VALUES (%s, %s)) AS v(isbn, qty) ON s.isbn = v.isbn "
          "WHEN MATCHED THEN UPDATE SET qty = s.qty + v.qty WHEN NOT MATCHED THEN INSERT (isbn, qty) VALUES (v.isbn, v.qty)",
 "on_conflict": "INSERT INTO book_stock (isbn, qty) VALUES (%s, %s) ON CONFLICT (isbn) DO UPDATE SET qty = book_stock.qty + EXCLUDED.qty",
}

def trial(kind, isolation):
    with psycopg.connect(DSN, autocommit=True) as c:
        c.execute("DROP TABLE IF EXISTS book_stock; CREATE TABLE book_stock (isbn text PRIMARY KEY, qty int NOT NULL)")
    a = psycopg.connect(DSN); b = psycopg.connect(DSN)
    for conn in (a, b):
        conn.execute(f"SET TRANSACTION ISOLATION LEVEL {isolation}")
    a.execute(STATEMENTS[kind], ("978-0-0000-0001-1", 3))          # A inserts, not committed yet
    out = {}
    def second():
        t0 = time.monotonic()
        try:
            b.execute(STATEMENTS[kind], ("978-0-0000-0001-1", 2))
            b.commit(); out["b"] = "committed"
        except psycopg.Error as e:
            out["b"] = f"{e.sqlstate} {type(e).__name__}"; b.rollback()
        out["b_waited_s"] = round(time.monotonic() - t0, 1)
    t = threading.Thread(target=second); t.start()
    time.sleep(1.0)                                                # B is now blocked on A's uncommitted row
    a.commit(); t.join()
    with psycopg.connect(DSN) as c:
        out["final_qty"] = c.execute("SELECT qty FROM book_stock").fetchone()[0]
    a.close(); b.close()
    return {"statement": kind, "isolation": isolation, **out}

with psycopg.connect(DSN) as c:
    print(json.dumps({"server": c.execute("SHOW server_version").fetchone()[0]}))
for iso in ("READ COMMITTED", "REPEATABLE READ"):
    for kind in ("merge", "on_conflict"):
        print(json.dumps(trial(kind, iso)))
