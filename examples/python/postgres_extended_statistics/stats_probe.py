"""PostgreSQL 18 extended statistics probe for the 2026-12-11 guide. Author: Sandeep Belgavi.
Synthetic book-order table: 20 genres x 10 subgenres; subgenre determines genre."""
import json, os, psycopg

conn = psycopg.connect(os.environ.get("PG_DSN", "host=127.0.0.1 port=5544 user=probe dbname=probe_stats"), autocommit=True)
cur = conn.cursor()
cur.execute("set max_parallel_workers_per_gather=0"); cur.execute("select version()"); print(cur.fetchone()[0])
cur.execute("drop table if exists book_orders, order_lines")
cur.execute("""create table book_orders(id bigint primary key, genre text not null, subgenre text not null, amount int not null)""")
cur.execute("""insert into book_orders
  select i, 'g'||((i%200)/10), 'g'||((i%200)/10)||'-s'||(i%10), 100 + i%500
  from generate_series(1,200000) i""")
cur.execute("""create table order_lines(order_id bigint not null, line int not null, qty int not null)""")
cur.execute("""insert into order_lines select i, l, 1 from generate_series(1,200000) i, generate_series(1,3) l""")
cur.execute("create index on order_lines(order_id)")
cur.execute("analyze book_orders"); cur.execute("analyze order_lines")

def est(sql):
    cur.execute("explain (format json) " + sql)
    plan = cur.fetchone()[0][0]["Plan"]
    return plan
def actual(sql):
    cur.execute("explain (analyze, format json, timing off, buffers off) " + sql)
    return cur.fetchone()[0][0]
Q = {
 "match": "select * from book_orders where genre='g3' and subgenre='g3-s4'",
 "mismatch": "select * from book_orders where genre='g3' and subgenre='g5-s1'",
 "groupby": "select genre, subgenre, count(*) from book_orders group by genre, subgenre",
 "join": "select sum(l.qty) from book_orders o join order_lines l on l.order_id=o.id where o.genre='g3' and o.subgenre='g3-s4'",
}
out = {}
def snap(label):
    r = {}
    for k, q in Q.items():
        a = actual(q); p = a["Plan"]
        node = p
        # find the scan on book_orders for row estimate
        def walk(n):
            if n.get("Relation Name") == "book_orders": return n
            for c in n.get("Plans", []):
                x = walk(c)
                if x: return x
        scan = walk(p) or p
        r[k] = {"top_node": p["Node Type"], "top_est_rows": p["Plan Rows"], "top_actual_rows": p["Actual Rows"],
                "book_orders_est": scan["Plan Rows"], "book_orders_actual": scan["Actual Rows"],
                "join_type": next((n["Node Type"] for n in [p] + p.get("Plans", []) if "Join" in n["Node Type"] or "Nested" in n["Node Type"]), None),
                "exec_ms": round(a["Execution Time"], 2)}
        if k == "join":
            def joins(n, acc):
                if "Join" in n["Node Type"] or n["Node Type"] == "Nested Loop": acc.append(n["Node Type"])
                for c in n.get("Plans", []): joins(c, acc)
                return acc
            r[k]["joins"] = joins(p, [])
    out[label] = r
    print(label, json.dumps(r, indent=1))

snap("no_extended_stats")
cur.execute("create statistics bo_dep (dependencies) on genre, subgenre from book_orders"); cur.execute("analyze book_orders")
cur.execute("select dependencies from pg_stats_ext where statistics_name='bo_dep'"); out["dependencies_values"] = str(cur.fetchone()[0]); print(out["dependencies_values"])
snap("dependencies")
cur.execute("drop statistics bo_dep")
cur.execute("create statistics bo_nd (ndistinct) on genre, subgenre from book_orders"); cur.execute("analyze book_orders")
snap("ndistinct")
cur.execute("drop statistics bo_nd")
cur.execute("create statistics bo_mcv (mcv) on genre, subgenre from book_orders"); cur.execute("analyze book_orders")
snap("mcv")
cur.execute("drop statistics bo_mcv")
cur.execute("create statistics bo_all (dependencies, ndistinct, mcv) on genre, subgenre from book_orders"); cur.execute("analyze book_orders")
snap("all_three")
cur.execute("drop statistics bo_all")
cur.execute("create statistics bo_mcv200 (mcv) on genre, subgenre from book_orders"); cur.execute("alter statistics bo_mcv200 set statistics 200"); cur.execute("analyze book_orders")
snap("mcv_target_200")
cur.execute("drop statistics bo_mcv200")

cur.execute("show default_statistics_target"); out["default_statistics_target"] = cur.fetchone()[0]
json.dump(out, open(os.environ.get("PROBE_OUT", "probe_output.json"), "w"), indent=1)
