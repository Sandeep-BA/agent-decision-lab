"""Show when PostgreSQL evaluates a cast before the filter that was meant to protect it.

Author: Sandeep Belgavi. Usage: PG_DSN="host=127.0.0.1 port=5526 user=postgres dbname=postgres" python probe_pg.py
Works in temporary tables only.
"""
import json
import os

import psycopg

DSN = os.environ.get("PG_DSN", "host=127.0.0.1 port=5526 user=postgres dbname=postgres")
SETUP = """
create temp table attr(id int primary key, kind text not null, val text not null);
insert into attr select g, 'pages', (100 + g % 400)::text from generate_series(1, 5000) g;
insert into attr select 5000 + g, 'title', 'Volume ' || g from generate_series(1, 5000) g;
create temp table kinds(kind text primary key, numeric_kind boolean not null);
insert into kinds values ('pages', true), ('title', false);
analyze attr; analyze kinds;
"""
QUERIES = {
    "filter first, cast second": "select count(*) from attr where kind = 'pages' and val::int > 450",
    "cast first, filter second": "select count(*) from attr where val::int > 450 and kind = 'pages'",
    "subquery filters, outer casts": "select count(*) from (select val from attr where kind = 'pages') s where val::int > 450",
    "filter comes from a join": "select count(*) from attr join kinds using (kind) where numeric_kind and val::int > 450",
    "expensive filter, cheap cast": "select count(*) from attr where slow_is_pages(kind) and val::int > 450",
    "CTE, inlined": "with p as (select val from attr where kind = 'pages') select count(*) from p where val::int > 450",
    "CTE, materialized": "with p as materialized (select val from attr where kind = 'pages') select count(*) from p where val::int > 450",
    "CASE around the cast": "select count(*) from attr where case when kind = 'pages' then val::int > 450 else false end",
    "expensive filter, CASE": "select count(*) from attr where case when slow_is_pages(kind) then val::int > 450 else false end",
    "pg_input_is_valid in CASE": "select count(*) from attr where case when pg_input_is_valid(val, 'int') then val::int > 450 else false end",
    "CASE around an aggregate": "select kind, case when kind = 'pages' then sum(val::int) end from attr group by kind",
    "aggregate with FILTER": "select kind, sum(val::int) filter (where kind = 'pages') from attr group by kind order by kind",
    "CASE with a constant bad branch": "select count(*) from attr where case when id > 0 then true else 1/0 > 1 end",
}


def run(conn, q):
    try:
        with conn.transaction():
            rows = conn.execute(q).fetchall()
        return "ok " + (str(rows[0][0]) if len(rows) == 1 else str(rows))
    except psycopg.Error as e:
        return f"ERROR {e.sqlstate}: {e.diag.message_primary}"


def main():
    with psycopg.connect(DSN, autocommit=True) as conn:
        conn.execute(SETUP)
        conn.execute("create function pg_temp.slow_is_pages(k text) returns boolean language plpgsql stable cost 1000 "
                     "as $$ begin return k = 'pages'; end $$")
        out = {"postgresql": conn.execute("show server_version").fetchone()[0], "results": {}, "plans": {}}
        for name, q in QUERIES.items():
            q = q.replace("slow_is_pages", "pg_temp.slow_is_pages")
            out["results"][name] = run(conn, q)
            print(f"{name}: {out['results'][name]}")
            if name in ("cast first, filter second", "expensive filter, cheap cast", "subquery filters, outer casts", "CTE, materialized", "filter comes from a join"):
                out["plans"][name] = [r[0] for r in conn.execute("explain (costs off) " + q)]
        conn.execute("create index attr_kind on attr(kind)")
        conn.execute("analyze attr")
        conn.execute("set enable_seqscan = off")
        out["results"]["cast first, with an index on kind"] = run(conn, QUERIES["cast first, filter second"])
        print("cast first, with an index on kind:", out["results"]["cast first, with an index on kind"])
        out["plans"]["cast first, with an index on kind"] = [r[0] for r in conn.execute("explain (costs off) " + QUERIES["cast first, filter second"])]
    with open("measured_pg.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, indent=1)
        f.write("\n")


if __name__ == "__main__":
    main()
