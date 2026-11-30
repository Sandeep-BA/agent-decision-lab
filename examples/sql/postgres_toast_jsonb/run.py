"""Measure TOAST behaviour for large jsonb values on a disposable local PostgreSQL cluster.
Author: Sandeep Belgavi. Synthetic Belgavi's Book Store order documents; no external data.
Companion to https://aicassindra.com/blogs/databases/postgres_toast_large_jsonb_reads.html
Run: DATABASE_URL=postgresql://postgres@127.0.0.1:5432/scratch python run.py > result.json
Use a disposable database: the script drops and creates orders_pglz and orders_lz4.
"""
import json, os, random, statistics, time

import psycopg

ROWS = 2000

def doc(i, rnd):
    lines = [{"isbn": f"978-{rnd.randrange(10**9):09d}", "qty": rnd.randint(1, 4),
              "note": "".join(rnd.choice("abcdefghijklmnopqrstuvwxyz ") for _ in range(120))} for _ in range(150)]
    return {"order_id": f"ORD-{i:06d}", "status": "paid", "customer": "Geetha", "lines": lines}

def timed(cur, sql, runs=7):
    ts = []
    for _ in range(runs):
        t = time.perf_counter(); cur.execute(sql); cur.fetchall(); ts.append((time.perf_counter() - t) * 1000)
    return round(statistics.median(ts), 1)

def buffers(cur, sql):
    cur.execute("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + sql)
    plan = cur.fetchone()[0][0]["Plan"]
    return plan.get("Shared Hit Blocks", 0) + plan.get("Shared Read Blocks", 0)

def main():
    out = {}
    with psycopg.connect(os.environ["DATABASE_URL"], autocommit=True) as c:
        cur = c.cursor()
        cur.execute("select version()"); out["version"] = cur.fetchone()[0]
        rnd = random.Random(7)
        docs = [json.dumps(doc(i, rnd)) for i in range(ROWS)]
        for comp in ("pglz", "lz4"):
            t = f"orders_{comp}"
            cur.execute(f"drop table if exists {t}")
            cur.execute(f"create table {t} (id int primary key, status text not null, body jsonb compression {comp})")
            with cur.copy(f"copy {t} (id, status, body) from stdin") as cp:
                for i, d in enumerate(docs):
                    cp.write_row((i, "paid", d))
            cur.execute(f"vacuum analyze {t}")
            cur.execute(f"""select pg_relation_size('{t}'), pg_relation_size(reltoastrelid),
                            avg(pg_column_size(body))::int, avg(octet_length(body::text))::int,
                            min(pg_column_compression(body)), count(*)
                            from {t}, pg_class where pg_class.oid = '{t}'::regclass group by 1, 2""")
            heap, toast, stored, text_len, method, n = cur.fetchone()
            r = {"heap_bytes": heap, "toast_bytes": toast, "avg_stored_value_bytes": stored,
                 "avg_text_length_bytes": text_len, "compression": method, "rows": n}
            for _ in range(2):  # warm the cache
                cur.execute(f"select body->>'status' from {t}"); cur.fetchall()
                cur.execute(f"select status from {t}"); cur.fetchall()
            r["ms_jsonb_key"] = timed(cur, f"select body->>'status' from {t}")
            r["ms_plain_column"] = timed(cur, f"select status from {t}")
            r["ms_whole_value"] = timed(cur, f"select body from {t}")
            r["buffers_jsonb_key"] = buffers(cur, f"select body->>'status' from {t}")
            r["buffers_plain_column"] = buffers(cur, f"select status from {t}")
            cur.execute(f"update {t} set body = jsonb_set(body, '{{status}}', '\"shipped\"')")
            cur.execute(f"select pg_relation_size(reltoastrelid) from pg_class where oid = '{t}'::regclass")
            r["toast_bytes_after_one_key_update"] = cur.fetchone()[0]
            cur.execute(f"update {t} set status = 'shipped'")
            cur.execute(f"select pg_relation_size(reltoastrelid) from pg_class where oid = '{t}'::regclass")
            r["toast_bytes_after_plain_column_update"] = cur.fetchone()[0]
            out[comp] = r
        cur.execute("show default_toast_compression"); out["default_toast_compression"] = cur.fetchone()[0]
    print(json.dumps(out, indent=2))

if __name__ == "__main__":
    main()
