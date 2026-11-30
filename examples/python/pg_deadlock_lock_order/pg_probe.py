"""Measure row-lock deadlocks between two transactions on a disposable PostgreSQL server. Author: Sandeep Belgavi.

Usage: python pg_probe.py "host=localhost port=55449 user=postgres dbname=postgres" > recorded_pg18.json

Never point this at a database you care about: it drops and recreates a table named order_lines.
Each case runs two sessions in threads. The probe controls the order of statements and sleeps only
to make one session block before the other asks for its second row.
"""
import json, re, sys, threading, time
import psycopg
from psycopg import errors

DSN = sys.argv[1] if len(sys.argv) > 1 else 'host=localhost port=55449 user=postgres dbname=postgres'
out = {'server_version': None, 'cases': []}


def reset(n_rows=6, reverse_physical=False):
    with psycopg.connect(DSN, autocommit=True) as c:
        c.execute('drop table if exists order_lines')
        c.execute('create table order_lines(id int primary key, batch text not null, qty int not null)')
        ids = range(n_rows, 0, -1) if reverse_physical else range(1, n_rows + 1)
        for i in ids:
            c.execute('insert into order_lines values (%s, %s, 0)', (i, 'nightly'))
        c.execute('analyze order_lines')


def session(name, steps, result, t0, deadlock_timeout_ms):
    """steps: list of (sql, params, sleep_after_s)."""
    rec = {'session': name, 'events': []}
    result[name] = rec
    conn = psycopg.connect(DSN)
    try:
        conn.execute(f"set deadlock_timeout = '{deadlock_timeout_ms}ms'")
        conn.execute(f"set application_name = '{name}'")
        conn.commit()
        for sql, params, pause in steps:
            start = time.perf_counter() - t0
            conn.execute(sql, params)
            end = time.perf_counter() - t0
            rec['events'].append({'sql': sql, 'params': list(params) if params else [], 'start_s': round(start, 3), 'end_s': round(end, 3)})
            if pause:
                time.sleep(pause)
        conn.commit()
        rec['outcome'] = 'committed'
        rec['commit_s'] = round(time.perf_counter() - t0, 3)
    except errors.DeadlockDetected as e:
        rec['outcome'] = 'aborted'
        rec['sqlstate'] = e.sqlstate
        rec['message'] = e.diag.message_primary
        # Process and transaction numbers differ on every run, so record the detail with digits masked.
        rec['detail'] = re.sub(r'\d+', 'N', e.diag.message_detail or '')
        rec['hint'] = e.diag.message_hint
        rec['context'] = e.diag.context
        rec['abort_s'] = round(time.perf_counter() - t0, 3)
        conn.rollback()
    finally:
        conn.close()


def run_case(name, a_steps, b_steps, b_delay_s, deadlock_timeout_ms, reverse_physical=False, note=''):
    reset(reverse_physical=reverse_physical)
    result = {}
    t0 = time.perf_counter()
    ta = threading.Thread(target=session, args=('T1', a_steps, result, t0, deadlock_timeout_ms))
    tb = threading.Thread(target=session, args=('T2', b_steps, result, t0, deadlock_timeout_ms))
    ta.start(); time.sleep(b_delay_s); tb.start(); ta.join(); tb.join()
    with psycopg.connect(DSN) as c:
        qty = c.execute('select id, qty from order_lines order by id').fetchall()
    out['cases'].append({'case': name, 'note': note, 'deadlock_timeout_ms': deadlock_timeout_ms,
                         'T1': result['T1'], 'T2': result['T2'], 'final_qty': qty})


U = 'update order_lines set qty = qty + 1 where id = %s'
LOCK_SORTED = 'select id from order_lines where id = any(%s) order by id for update'

with psycopg.connect(DSN) as c:
    out['server_version'] = c.execute('show server_version').fetchone()[0]

# 1. Opposite order, default-like timeout of 1 s: T1 locks 1 then 2, T2 locks 2 then 1.
run_case('opposite_order_1000ms', [(U, (1,), 0.3), (U, (2,), 0)], [(U, (2,), 0.3), (U, (1,), 0)], 0.1, 1000,
         note='T1 updates row 1, T2 row 2; each then asks for the other row.')
# 2. Same with a 200 ms deadlock_timeout.
run_case('opposite_order_200ms', [(U, (1,), 0.3), (U, (2,), 0)], [(U, (2,), 0.3), (U, (1,), 0)], 0.1, 200,
         note='Same schedule; deadlock_timeout 200 ms in both sessions.')
# 3. Sorted: both lock their rows with one ordered SELECT ... FOR UPDATE first.
run_case('sorted_for_update', [(LOCK_SORTED, ([2, 1],), 0.3), (U, (1,), 0), (U, (2,), 0)],
         [(LOCK_SORTED, ([1, 2],), 0.3), (U, (2,), 0), (U, (1,), 0)], 0.1, 1000,
         note='Both sessions first run SELECT ... WHERE id = ANY(...) ORDER BY id FOR UPDATE, whatever order their own list has.')
# 4. Single statements whose plans visit rows in different orders: a slow BEFORE UPDATE trigger spreads the
#    row locks over time. T1 updates by primary key list (index order), T2 by batch name (sequential scan,
#    physical order), with the table inserted in descending id order.
with psycopg.connect(DSN, autocommit=True) as c:
    c.execute("""create or replace function slow_row() returns trigger language plpgsql as
                 $$ begin perform pg_sleep(0.15); return new; end $$""")
reset(reverse_physical=True)
with psycopg.connect(DSN, autocommit=True) as c:
    c.execute('create trigger slow before update on order_lines for each row execute function slow_row()')
    phys = [r[0] for r in c.execute('select id from order_lines order by ctid').fetchall()]
    plan_a = [r[0] for r in c.execute('explain (costs off) update order_lines set qty = qty + 1 where id = any(%s)', ([1, 2, 3, 4, 5, 6],)).fetchall()]
    plan_b = [r[0] for r in c.execute("explain (costs off) update order_lines set qty = qty + 1 where batch = 'nightly'").fetchall()]
    c.execute('set enable_seqscan = off')
    plan_a_forced = [r[0] for r in c.execute('explain (costs off) update order_lines set qty = qty + 1 where id = any(%s)', ([1, 2, 3, 4, 5, 6],)).fetchall()]


def run_statements(name, a_sql, a_params, b_sql, b_params, a_settings, note):
    result = {}
    t0 = time.perf_counter()

    def sess(nm, sql, params, settings):
        rec = {'session': nm}
        result[nm] = rec
        conn = psycopg.connect(DSN)
        try:
            conn.execute("set deadlock_timeout = '1000ms'")
            for s in settings:
                conn.execute(s)
            conn.execute(sql, params)
            conn.commit()
            rec['outcome'] = 'committed'
            rec['commit_s'] = round(time.perf_counter() - t0, 3)
        except errors.DeadlockDetected as e:
            rec['outcome'] = 'aborted'
            rec['sqlstate'] = e.sqlstate
            rec['abort_s'] = round(time.perf_counter() - t0, 3)
            conn.rollback()
        finally:
            conn.close()
    reset(reverse_physical=True)
    with psycopg.connect(DSN, autocommit=True) as c:
        c.execute('create trigger slow before update on order_lines for each row execute function slow_row()')
    t0 = time.perf_counter()
    ta = threading.Thread(target=sess, args=('T1', a_sql, a_params, a_settings))
    tb = threading.Thread(target=sess, args=('T2', b_sql, b_params, []))
    ta.start(); time.sleep(0.05); tb.start(); ta.join(); tb.join()
    with psycopg.connect(DSN) as c:
        qty = c.execute('select id, qty from order_lines order by id').fetchall()
    out['cases'].append({'case': name, 'note': note, 'T1': result['T1'], 'T2': result['T2'], 'final_qty': qty})


run_statements('one_statement_each_index_vs_seqscan',
               'update order_lines set qty = qty + 1 where id = any(%s)', ([1, 2, 3, 4, 5, 6],),
               "update order_lines set qty = qty + 1 where batch = 'nightly'", (),
               ['set enable_seqscan = off'],
               'T1 updates by id list through the primary key index (ascending id); T2 updates by batch with a sequential scan (physical order, inserted descending). Each row update sleeps 150 ms in a trigger.')
run_statements('one_statement_each_locked_in_id_order_first',
               'with l as (select id from order_lines where id = any(%s) order by id for update) update order_lines o set qty = qty + 1 from l where o.id = l.id', ([1, 2, 3, 4, 5, 6],),
               "with l as (select id from order_lines where batch = 'nightly' order by id for update) update order_lines o set qty = qty + 1 from l where o.id = l.id", (),
               [], 'Both statements lock their rows in id order with a FOR UPDATE CTE before updating.')
out['plans'] = {'T1_default': plan_a, 'T1_enable_seqscan_off': plan_a_forced, 'T2': plan_b, 'physical_order': phys}
with psycopg.connect(DSN, autocommit=True) as c:
    c.execute('drop table if exists order_lines')
    c.execute('drop function if exists slow_row() cascade')
json.dump(out, sys.stdout, indent=1)
print()
