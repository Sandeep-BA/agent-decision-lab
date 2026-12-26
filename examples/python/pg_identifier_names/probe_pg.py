"""What PostgreSQL does with names longer than 63 bytes. Uses schema long_names_probe. Author: Sandeep Belgavi."""
import json
import os
import sys

import psycopg
from psycopg.rows import dict_row

from names import short_name

DSN = os.environ.get("PG_DSN", "host=127.0.0.1 port=5432 user=postgres dbname=postgres")
A = "ix_customer_support_case_history_customer_id_opened_at_status_priority"
B = A + "_channel"
PART = "customer_support_case_history_archive_partition_for_events_of_month_"
CHECK = "ck_customer_support_case_history_status_is_one_of_the_allowed_values"
COL = "average_first_response_minutes_for_priority_customers_in_quarter_"
STEPS = []


def run(c, label, sql, args=None):
    notes = []

    def handler(d):
        notes.append([d.sqlstate, d.severity])

    c.add_notice_handler(handler)
    try:
        cur = c.execute(sql, args)
        out = cur.fetchall() if cur.description else cur.statusmessage
    except psycopg.Error as e:
        out = "error " + e.sqlstate
    c.remove_notice_handler(handler)
    STEPS.append({"step": label, "result": json.loads(json.dumps(out)), "notices": notes})


def main():
    with psycopg.connect(DSN, autocommit=True) as c:
        c.execute("drop schema if exists long_names_probe cascade")
        c.execute("create schema long_names_probe")
        c.execute("set search_path = long_names_probe")
        run(c, "limit", "show max_identifier_length")
        c.execute("create table history(id bigint primary key, customer_id bigint, opened_at timestamptz, status text, priority int, channel text)")
        run(c, "first index", f"create index if not exists {A} on history(customer_id, opened_at, status, priority)")
        run(c, "second index, if not exists", f"create index if not exists {B} on history(customer_id, opened_at, status, priority, channel)")
        run(c, "second index, plain create", f"create index {B} on history(customer_id, opened_at, status, priority, channel)")
        run(c, "indexes that exist", "select indexname from pg_indexes where schemaname = 'long_names_probe' order by 1")
        run(c, "lookup with an untyped parameter", "select count(*) from pg_indexes where schemaname = 'long_names_probe' and indexname = %s", (A,))
        run(c, "lookup with a text parameter", "select count(*) from pg_indexes where schemaname = 'long_names_probe' and indexname = %s::text", (A,))
        c.execute("create table ev(at date not null, id int) partition by range (at)")
        for month, start, end in (("2026_11", "2026-11-01", "2026-12-01"), ("2026_12", "2026-12-01", "2027-01-01")):
            run(c, "partition " + month, f"create table if not exists {PART}{month} partition of ev for values from ('{start}') to ('{end}')")
        run(c, "row for November", "insert into ev values ('2026-11-15', 1)")
        run(c, "row for December", "insert into ev values ('2026-12-15', 2)")
        c.execute("create table ev_default partition of ev default")
        run(c, "row for December, default partition present", "insert into ev values ('2026-12-15', 2)")
        run(c, "rows per partition", "select tableoid::regclass::text, count(*) from ev group by 1 order by 1")
        run(c, "constraint v1", f"alter table history add constraint {CHECK}_v1 check (status <> '')")
        run(c, "drop constraint v2 if exists", f"alter table history drop constraint if exists {CHECK}_v2")
        run(c, "constraints left", "select count(*) from pg_constraint where conrelid = 'history'::regclass and contype = 'c'")
        with c.cursor(row_factory=dict_row) as cur:
            row = cur.execute(f"select 11 as {COL}one, 22 as {COL}two").fetchone()
        STEPS.append({"step": "two long column aliases as a dict", "result": list(row.values()), "notices": []})
        c.execute("set client_min_messages = warning")
        run(c, "second index, notices off", f"create index if not exists {B} on history(customer_id, opened_at, status, priority, channel)")
        c.execute("reset client_min_messages")
        for name, cols in ((A, "priority"), (B, "priority, channel")):
            run(c, "shortened " + name[-8:], f"create index if not exists {short_name(name)} on history(customer_id, opened_at, status, {cols})")
        run(c, "indexes after shortening", "select indexname from pg_indexes where schemaname = 'long_names_probe' and tablename = 'history' order by 1")
        c.execute("drop schema long_names_probe cascade")
        version = c.execute("show server_version").fetchone()[0].split()[0]
    path = sys.argv[1] if len(sys.argv) > 1 else "my_measured_pg.json"
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"server_version": version, "steps": STEPS}, f, indent=1)
        f.write("\n")
    for s in STEPS:
        print(s["step"], "|", s["result"], "|", s["notices"])


if __name__ == "__main__":
    main()
