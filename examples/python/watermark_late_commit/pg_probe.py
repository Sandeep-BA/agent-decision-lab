"""Measure an updated_at watermark extract against a late-committing transaction on PostgreSQL. Author: Sandeep Belgavi.

Two connections write, a third extracts. Timings are deterministic by construction: the probe
controls the order of BEGIN, UPDATE, COMMIT and each extract, and sleeps only to separate timestamps.
"""
import json, sys, time
import psycopg

DSN = sys.argv[1] if len(sys.argv) > 1 else 'host=localhost port=55448 user=postgres dbname=postgres'
out = {'server_version': None, 'steps': [], 'results': {}}


def log(step, **kv):
    out['steps'].append({'step': step, **kv})


setup = psycopg.connect(DSN, autocommit=True)
out['server_version'] = setup.execute('show server_version').fetchone()[0]
setup.execute('drop table if exists cases')
setup.execute("""create table cases(id int primary key, status text not null,
                 updated_at timestamptz not null default now())""")
setup.execute("insert into cases(id,status,updated_at) values (1,'open','2026-11-08 00:00:00+00'),(2,'open','2026-11-08 00:00:00+00')")
for row in setup.execute("select slot_name from pg_replication_slots where slot_name='cases_slot'").fetchall():
    setup.execute("select pg_drop_replication_slot('cases_slot')")
setup.execute("select pg_create_logical_replication_slot('cases_slot','test_decoding')")

a = psycopg.connect(DSN)          # long transaction (the agent step that holds its transaction open)
b = psycopg.connect(DSN)          # short transaction
x = psycopg.connect(DSN, autocommit=True)  # extractor


def extract(where, params):
    rows = x.execute('select id, status, updated_at from cases where ' + where + ' order by updated_at, id', params).fetchall()
    return [(r[0], r[1], r[2].isoformat()) for r in rows]


def oldest_write_xact_start():
    # Start time of the oldest transaction that has an assigned xid (that is, it has written), excluding this session.
    r = x.execute("""select min(xact_start) from pg_stat_activity
                     where backend_xid is not null and pid <> pg_backend_pid()""").fetchone()[0]
    return r


wm0 = '2026-11-08 00:00:00+00'
a.execute("update cases set status='refund_pending', updated_at=now() where id=1")
ta = a.execute('select updated_at from cases where id=1').fetchone()[0]
log('A: BEGIN; UPDATE id=1 with updated_at=now() (not committed)', a_updated_at=ta.isoformat())
time.sleep(1.2)
b.execute("update cases set status='closed', updated_at=now() where id=2")
b.commit()
tb = setup.execute('select updated_at from cases where id=2').fetchone()[0]
log('B: UPDATE id=2 and COMMIT', b_updated_at=tb.isoformat())

# Run 1 of each strategy while A is still open.
r1 = extract('updated_at > %s', (wm0,))
wm_naive = max(r[2] for r in r1)
held = oldest_write_xact_start()
log('extract run 1 (A still open)', rows=r1, naive_next_watermark=wm_naive, oldest_open_write_xact_start=held.isoformat() if held else None)
wm_capped = min(wm_naive, held.isoformat()) if held else wm_naive

time.sleep(0.5)
a.commit()
log('A: COMMIT (its row keeps the earlier updated_at)')

r2_naive = extract('updated_at > %s', (wm_naive,))
r2_lookback = extract("updated_at > %s::timestamptz - interval '5 seconds'", (wm_naive,))
r2_capped = extract('updated_at >= %s', (wm_capped,))
changes = setup.execute("select lsn::text, xid::text, data from pg_logical_slot_get_changes('cases_slot', null, null)").fetchall()
log('extract run 2', naive=r2_naive, lookback_5s=r2_lookback, capped_at_oldest_open=r2_capped)
out['results'] = {
    'naive_missed_id1': all(r[0] != 1 for r in r1 + r2_naive),
    'lookback_rows_run2': [r[0] for r in r2_lookback],
    'capped_rows_run2': [r[0] for r in r2_capped],
    'capped_watermark_after_run1': wm_capped,
    'commit_order_changes': [c[2] for c in changes if c[2].startswith('table')],
    'a_timestamp_before_b': ta < tb,
}
setup.execute("select pg_drop_replication_slot('cases_slot')")
for c in (a, b, x, setup):
    c.close()
print(json.dumps(out, indent=1, default=str))
