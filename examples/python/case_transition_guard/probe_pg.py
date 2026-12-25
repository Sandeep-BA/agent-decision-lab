"""Measure where PostgreSQL refuses an illegal case transition. Author: Sandeep Belgavi.
Needs a disposable PostgreSQL 18 database: set PG_DSN (see .env.example). Synthetic data only.
Writes measured_pg.json next to this file."""
import json, os, threading
from pathlib import Path
import psycopg

DSN = os.environ.get('PG_DSN', 'host=127.0.0.1 port=5491 user=postgres dbname=postgres')
out = {}


def q(cur, sql, params=None):
    try:
        cur.execute(sql, params)
        return cur.fetchall() if cur.description else cur.statusmessage
    except psycopg.Error as e:
        return f'ERROR {e.sqlstate}: {str(e).splitlines()[0]}'


with psycopg.connect(DSN, autocommit=True) as c:
    cur = c.cursor()
    out['version'] = q(cur, 'select version()')[0][0]
    for s in ['drop table if exists help_case', 'drop table if exists case_transition', 'drop table if exists case_status']:
        q(cur, s)
    q(cur, "create table case_status(status text primary key)")
    q(cur, "insert into case_status values ('open'),('waiting_customer'),('refund_pending'),('refunded'),('closed')")
    q(cur, "create table case_transition(from_status text references case_status, to_status text references case_status, primary key(from_status,to_status))")
    q(cur, """insert into case_transition values ('open','waiting_customer'),('waiting_customer','open'),('open','refund_pending'),
              ('refund_pending','refunded'),('refunded','closed'),('open','closed'),('waiting_customer','closed')""")
    q(cur, """create table help_case(id text primary key, status text not null references case_status,
              prev_status text, version int not null default 1,
              foreign key (prev_status, status) references case_transition(from_status, to_status))""")
    q(cur, "insert into help_case(id,status) values ('CASE-1301','open'),('CASE-1302','open')")
    a1 = {}
    # legal move: open -> refund_pending
    a1['legal open->refund_pending'] = q(cur, "update help_case set prev_status=status, status='refund_pending', version=version+1 where id='CASE-1301' and status='open'")
    # illegal move: refund_pending -> closed (skips refunded)
    a1['illegal refund_pending->closed'] = q(cur, "update help_case set prev_status=status, status='closed', version=version+1 where id='CASE-1301' and status='refund_pending'")
    # stale expected-from: agent thinks it's still open
    a1['stale expected open (actual refund_pending)'] = q(cur, "update help_case set prev_status=status, status='closed', version=version+1 where id='CASE-1301' and status='open'")
    # write that sets prev_status to a lie: the FK only checks the pair, so a writer that lies about prev_status passes
    a1['forged prev_status (claims open->closed)'] = q(cur, "update help_case set prev_status='open', status='closed', version=version+1 where id='CASE-1301'")
    a1['after forged'] = q(cur, "select status, prev_status, version from help_case where id='CASE-1301'")
    # trigger that derives prev_status from OLD so callers cannot forge it
    # fires whenever an UPDATE names the status column, even with the same value, so a self-move is a pair too
    q(cur, """create or replace function case_prev() returns trigger language plpgsql as $$
              begin new.prev_status := old.status; new.version := old.version + 1; return new; end $$""")
    q(cur, "create trigger case_prev before update of status on help_case for each row execute function case_prev()")
    q(cur, "update help_case set status='open', prev_status=null where id='CASE-1302'")
    a1['trigger: legal open->refund_pending'] = q(cur, "update help_case set status='refund_pending' where id='CASE-1302'")
    a1['trigger: forged prev open, refund_pending->closed'] = q(cur, "update help_case set prev_status='open', status='closed' where id='CASE-1302'")
    a1['trigger: final'] = q(cur, "select status, prev_status, version from help_case where id='CASE-1302'")
    a1['trigger: null prev, refund_pending->closed'] = q(cur, "update help_case set prev_status=null, status='closed' where id='CASE-1302'")
    a1['trigger: legal refund_pending->refunded'] = q(cur, "update help_case set status='refunded' where id='CASE-1302'")
    a1['trigger: same status again refunded->refunded'] = q(cur, "update help_case set status='refunded' where id='CASE-1302'")
    a1['trigger: update without status column'] = q(cur, "update help_case set version=version where id='CASE-1302'")
    a1['trigger: final 2'] = q(cur, "select status, prev_status, version from help_case where id='CASE-1302'")
    out['article1'] = a1

    # race: two agent writers read 'open' and both move it, with and without the expected-from guard
    q(cur, "update help_case set status='open' where id='CASE-1302'")  # refund_pending -> open is not in the table
    q(cur, "drop trigger case_prev on help_case")
    q(cur, "update help_case set prev_status=null, status='open', version=1 where id='CASE-1302'")

    def race(guarded):
        results = {}
        barrier = threading.Barrier(2)
        def writer(name, target):
            with psycopg.connect(DSN) as cc:
                k = cc.cursor()
                k.execute("select status, version from help_case where id='CASE-1302'")
                st, ver = k.fetchone()
                barrier.wait()
                where = "id='CASE-1302' and status=%s and version=%s" if guarded else "id='CASE-1302'"
                params = (target, st, ver) if guarded else (target,)
                try:
                    k.execute("update help_case set prev_status=status, status=%s, version=version+1 where " + where, params)
                    results[name] = f'rows={k.rowcount}'
                    cc.commit()
                except psycopg.Error as e:
                    results[name] = f'ERROR {e.sqlstate}'
                    cc.rollback()
        t1 = threading.Thread(target=writer, args=('agent_a->refund_pending', 'refund_pending'))
        t2 = threading.Thread(target=writer, args=('agent_b->waiting_customer', 'waiting_customer'))
        t1.start(); t2.start(); t1.join(); t2.join()
        results['final'] = q(cur, "select status, prev_status, version from help_case where id='CASE-1302'")
        q(cur, "update help_case set prev_status=null, status='open', version=1 where id='CASE-1302'")
        return results
    a1['race unguarded'] = race(False)
    a1['race guarded (status+version)'] = race(True)

    q(cur, "update help_case set status='refund_pending', prev_status='open' where id='CASE-1302'")
    a1['null prev_status bypasses the foreign key'] = q(cur, "update help_case set prev_status=null, status='closed' where id='CASE-1302'")

Path(__file__).with_name('measured_pg.json').write_text(json.dumps(out, indent=1, default=str) + '\n', encoding='utf-8')
print(json.dumps(out, indent=1, default=str))
