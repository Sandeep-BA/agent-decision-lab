"""Measure what an agent role can do with table grants and with SECURITY DEFINER functions on PostgreSQL.

Author: Sandeep Belgavi. Usage: PG_DSN="host=127.0.0.1 port=5526 user=postgres dbname=postgres" python probe_pg.py
Creates and drops the database agent_fn_probe and three roles. Use a disposable cluster only.
"""
import json
import os

import psycopg
from psycopg import sql

ADMIN = os.environ.get("PG_DSN", "host=127.0.0.1 port=5526 user=postgres dbname=postgres")
DB = "agent_fn_probe"

SCHEMA = """
create role store_owner nologin;
create role table_agent login;
create role function_agent login;
create schema store authorization store_owner;
set role store_owner;
create table store.refund_case(id text primary key, status text not null, amount int not null, approved_by text);
insert into store.refund_case values ('CASE-2701','approved',400,'Geetha'), ('CASE-2702','open',900,null);
create table store.limits(max_refund int not null);
insert into store.limits values (500);

create function store.pay_refund(p_case text) returns text language plpgsql security definer as $$
declare c store.refund_case; cap int;
begin
  select max_refund into cap from limits;
  select * into c from store.refund_case where id = p_case for update;
  if c.id is null then return 'refused: unknown case'; end if;
  if c.status <> 'approved' then return 'refused: case is ' || c.status; end if;
  if c.amount > cap then return 'refused: above the limit of ' || cap; end if;
  update store.refund_case set status = 'refunded' where id = p_case;
  return 'refunded';
end $$;
alter function store.pay_refund(text) set search_path = store, public;
"""


def attempt(conn, statement, params=None):
    try:
        cur = conn.execute(statement, params)
        out = cur.fetchone()[0] if cur.description else f"{cur.statusmessage}"
        return str(out)
    except psycopg.Error as e:
        return f"ERROR {e.sqlstate}: {e.diag.message_primary}"


def main():
    with psycopg.connect(ADMIN, autocommit=True) as a:
        a.execute(sql.SQL("drop database if exists {}").format(sql.Identifier(DB)))
        for r in ("table_agent", "function_agent", "store_owner"):
            a.execute(sql.SQL("drop role if exists {}").format(sql.Identifier(r)))
        a.execute(sql.SQL("create database {}").format(sql.Identifier(DB)))
        version = a.execute("show server_version").fetchone()[0]
    dsn = psycopg.conninfo.make_conninfo(ADMIN, dbname=DB)
    out = {"postgresql": version, "steps": []}

    def note(name, result):
        out["steps"].append({"step": name, "result": result})
        print(f"{name}: {result}")

    owner = psycopg.connect(dsn, autocommit=True)
    owner.execute(SCHEMA)
    note("execute granted to PUBLIC by default",
         str(owner.execute("select has_function_privilege('function_agent','store.pay_refund(text)','execute')").fetchone()[0]))
    owner.execute("revoke execute on function store.pay_refund(text) from public")
    owner.execute("grant usage on schema store to table_agent, function_agent")
    owner.execute("grant select, update on store.refund_case to table_agent")
    owner.execute("grant execute on function store.pay_refund(text) to function_agent")
    owner.execute("reset role")

    def as_role(role):
        return psycopg.connect(psycopg.conninfo.make_conninfo(dsn, user=role), autocommit=True)

    t, f = as_role("table_agent"), as_role("function_agent")
    note("table agent: pay an unapproved case", attempt(t, "update store.refund_case set status='refunded' where id='CASE-2702'"))
    note("table agent: raise the amount", attempt(t, "update store.refund_case set amount=5000 where id='CASE-2701'"))
    owner.execute("update store.refund_case set status='open' where id='CASE-2702'")
    owner.execute("update store.refund_case set amount=400 where id='CASE-2701'")
    note("function agent: update the table directly", attempt(f, "update store.refund_case set status='refunded'"))
    note("function agent: read the table directly", attempt(f, "select amount from store.refund_case"))
    note("function agent: pay the unapproved case", attempt(f, "select store.pay_refund('CASE-2702')"))
    note("function agent: pay the approved case", attempt(f, "select store.pay_refund('CASE-2701')"))
    note("function agent: pay it again", attempt(f, "select store.pay_refund('CASE-2701')"))
    f.close()

    # The limit table is read by an unqualified name. With no fixed search_path the caller decides what it means.
    def reset():
        owner.execute("update store.refund_case set status='approved', amount=900 where id='CASE-2702'")

    for label, setting in (("path = store, public", "set search_path = store, public"),
                           ("path = store, public, pg_temp", "set search_path = store, public, pg_temp"),
                           ("no fixed path", "reset search_path")):
        owner.execute("alter function store.pay_refund(text) " + setting)
        reset()
        f = as_role("function_agent")
        note(f"{label}: 900 against a limit of 500", attempt(f, "select store.pay_refund('CASE-2702')"))
        attempt(f, "create temp table limits as select 100000 as max_refund")
        note(f"{label}: caller has a private temp table named limits", attempt(f, "select store.pay_refund('CASE-2702')"))
        reset()
        note(f"{label}: caller grants select on it to public", attempt(f, "grant select on limits to public"))
        note(f"{label}: pay 900 again", attempt(f, "select store.pay_refund('CASE-2702')"))
        f.close()
    # Schema-qualified names do not depend on the path at all.
    body = owner.execute("select prosrc from pg_proc where proname = 'pay_refund'").fetchone()[0].replace("from limits", "from store.limits")
    owner.execute(sql.SQL("create or replace function store.pay_refund(p_case text) returns text language plpgsql security definer as {}").format(sql.Literal(body)))
    reset()
    f = as_role("function_agent")
    attempt(f, "create temp table limits as select 100000 as max_refund")
    attempt(f, "grant select on limits to public")
    note("qualified name, no fixed path: pay 900 with the granted temp table", attempt(f, "select store.pay_refund('CASE-2702')"))
    f.close()
    t.close()
    owner.close()
    with psycopg.connect(ADMIN, autocommit=True) as a:
        a.execute(sql.SQL("drop database {}").format(sql.Identifier(DB)))
        for r in ("table_agent", "function_agent", "store_owner"):
            a.execute(sql.SQL("drop role {}").format(sql.Identifier(r)))
    with open("measured_pg.json", "w", encoding="utf-8", newline="\n") as fh:
        json.dump(out, fh, indent=1)
        fh.write("\n")


if __name__ == "__main__":
    main()
