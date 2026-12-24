"""Run the soft-delete measurements on a scratch PostgreSQL database.

Author: Sandeep Belgavi. Usage: python probe_pg.py "postgresql://user@localhost:5432/scratch"
It drops and re-creates schema bs and role agent_tool: never point it at a real database.
"""
import json, sys
import psycopg

SETUP = """
drop schema if exists bs cascade; create schema bs;
drop role if exists agent_tool; create role agent_tool;
create table bs.cases(id text primary key, order_ref text not null, customer text not null, status text not null,
  deleted_at timestamptz);
create unique index cases_order_full on bs.cases(order_ref);
create table bs.case_notes(id serial primary key, case_id text not null references bs.cases(id), body text not null);
insert into bs.cases values
 ('CASE-5101','ORD-701','Geetha','open',null),
 ('CASE-5102','ORD-702','Jenya','open','2026-12-20 10:00+05:30'),
 ('CASE-5103','ORD-703','Tanishka','refund_pending',null),
 ('CASE-5104','ORD-704','Dinky','open','2026-12-21 09:00+05:30'),
 ('CASE-5105','ORD-705','Hansini','closed',null);
create view bs.active_cases as select id, order_ref, customer, status from bs.cases where deleted_at is null;
"""

def q(conn, sql, args=()):
    try:
        cur = conn.execute(sql, args)
        if cur.description:
            return [list(r) for r in cur.fetchall()]
        return 'ok, rowcount=%d' % cur.rowcount
    except Exception as e:
        conn.rollback() if not conn.autocommit else None
        return 'error: ' + str(e).splitlines()[0]

def main(dsn):
    c = psycopg.connect(dsn, autocommit=True)
    out = {'server': c.execute('show server_version').fetchone()[0], 'steps': []}
    c.execute(SETUP)
    step = lambda name, sql, args=(): out['steps'].append({'step': name, 'sql': sql.strip(), 'result': q(c, sql, args)})
    step('tool reads the table, no filter', "select id from bs.cases where status='open' order by id")
    step('tool reads the view', "select id from bs.active_cases where status='open' order by id")
    step('count on table vs view', "select (select count(*) from bs.cases), (select count(*) from bs.active_cases)")
    step('note attached to a deleted case', "insert into bs.case_notes(case_id, body) values ('CASE-5102','agent follow-up')")
    step('re-create a case for ORD-702 with the full unique index', "insert into bs.cases values ('CASE-5106','ORD-702','Jenya','open',null)")
    c.execute('drop index bs.cases_order_full')
    c.execute('create unique index cases_order_live on bs.cases(order_ref) where deleted_at is null')
    step('re-create a case for ORD-702 with a partial unique index', "insert into bs.cases values ('CASE-5106','ORD-702','Jenya','open',null)")
    step('restore CASE-5102 while CASE-5106 is live', "update bs.cases set deleted_at=null where id='CASE-5102'")
    # Row-level security for the agent role.
    c.execute('grant usage on schema bs to agent_tool; grant select, update on bs.cases to agent_tool; grant select, insert on bs.case_notes to agent_tool; grant usage on sequence bs.case_notes_id_seq to agent_tool')
    c.execute('alter table bs.cases enable row level security')
    c.execute("create policy live_only on bs.cases for all to agent_tool using (deleted_at is null)")
    c.execute('set role agent_tool')
    step('agent role, RLS: select open cases', "select id from bs.cases where status='open' order by id")
    step('agent role, RLS: update a deleted case', "update bs.cases set status='closed' where id='CASE-5104'")
    step('agent role, RLS: soft-delete a live case', "update bs.cases set deleted_at=now() where id='CASE-5103'")
    step('agent role, RLS: note on a deleted case', "insert into bs.case_notes(case_id, body) values ('CASE-5104','agent note')")
    c.execute('reset role')
    c.execute('drop policy live_only on bs.cases')
    c.execute("create policy live_read on bs.cases for select to agent_tool using (deleted_at is null)")
    c.execute("create policy live_update on bs.cases for update to agent_tool using (deleted_at is null) with check (true)")
    c.execute('set role agent_tool')
    step('agent role, separate WITH CHECK: soft-delete a live case', "update bs.cases set deleted_at=now() where id='CASE-5103'")
    c.execute('reset role')
    # The two guards the model calls service_function and live_check.
    c.execute("""create function bs.soft_delete_case(p_id text) returns void language sql security definer
      set search_path = bs, pg_temp as $$ update bs.cases set deleted_at = now() where id = p_id and deleted_at is null $$""")
    c.execute('revoke all on function bs.soft_delete_case(text) from public; grant execute on function bs.soft_delete_case(text) to agent_tool')
    c.execute("""create function bs.note_needs_live_case() returns trigger language plpgsql security definer
      set search_path = bs, pg_temp as $$ begin
        if not exists (select 1 from bs.cases where id = new.case_id and deleted_at is null) then
          raise exception 'case % is deleted', new.case_id using errcode = 'P0001';
        end if; return new; end $$""")
    c.execute('create trigger note_live before insert on bs.case_notes for each row execute function bs.note_needs_live_case()')
    c.execute('set role agent_tool')
    step('agent role: soft-delete through the security definer function', "select bs.soft_delete_case('CASE-5103')")
    step('agent role: CASE-5103 is no longer visible', "select id from bs.cases where id='CASE-5103'")
    step('agent role, trigger: note on a deleted case', "insert into bs.case_notes(case_id, body) values ('CASE-5104','agent note')")
    step('agent role, trigger: note on a live case', "insert into bs.case_notes(case_id, body) values ('CASE-5101','agent note')")
    c.execute('reset role')
    print(json.dumps(out, indent=1, default=str))

if __name__ == '__main__':
    main(sys.argv[1])
