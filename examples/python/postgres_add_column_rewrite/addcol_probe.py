"""Which ALTER TABLE ... ADD COLUMN / ALTER COLUMN forms rewrite the table on PostgreSQL 18. Author: Sandeep Belgavi. Creates and drops its own table in the database named by PGURL; use a scratch database.
A rewrite is detected by a changed pg_relation_filenode(). Timings are one local run each, 1,000,000 rows."""
import os, time, psycopg

ROWS = 1_000_000
CASES = [
    ('add column, no default', "alter table t add column c_plain text"),
    ('add column default 0', "alter table t add column c_zero int not null default 0"),
    ("add column default 'pending'", "alter table t add column c_status text default 'pending'"),
    ('add column default now()', "alter table t add column c_now timestamptz default now()"),
    ('add column default clock_timestamp()', "alter table t add column c_clock timestamptz default clock_timestamp()"),
    ('add column default gen_random_uuid()', "alter table t add column c_uuid uuid default gen_random_uuid()"),
    ('add column default random()', "alter table t add column c_rand float8 default random()"),
    ('add column generated stored', "alter table t add column c_gs int generated always as (id * 2) stored"),
    ('add column generated virtual', "alter table t add column c_gv int generated always as (id * 3) virtual"),
    ('alter type varchar(20) -> varchar(40)', "alter table t alter column note type varchar(40)"),
    ('alter type int -> bigint', "alter table t alter column qty type bigint"),
    ('set not null (scan, no rewrite)', "alter table t alter column qty set not null"),
]
with psycopg.connect(os.environ.get('PGURL', 'host=127.0.0.1 port=55416 user=probe dbname=postgres'), autocommit=True) as c:
    print('server', c.execute('show server_version').fetchone()[0])
    c.execute('drop table if exists t')
    c.execute('create table t (id int primary key, note varchar(20), qty int)')
    c.execute('insert into t select g, \'n\' || g, mod(g, 100) from generate_series(1, ' + str(ROWS) + ') g')
    c.execute('vacuum analyze t')
    for name, sql in CASES:
        before = c.execute("select pg_relation_filenode('t'), pg_relation_size('t')").fetchone()
        t0 = time.perf_counter(); c.execute(sql); ms = (time.perf_counter() - t0) * 1000
        after = c.execute("select pg_relation_filenode('t'), pg_relation_size('t')").fetchone()
        print(f'{name:40} rewrite={before[0] != after[0]!s:5} ms={ms:9.1f} size_mb={after[1] / 1048576:7.1f}')
    # what each default looks like on read
    r = c.execute("select count(distinct c_now), count(distinct c_clock), count(distinct c_uuid), count(*) filter (where c_zero = 0), count(*) filter (where c_status = 'pending') from t").fetchone()
    print('distinct now()', r[0], '| distinct clock_timestamp()', r[1], '| distinct uuid', r[2], '| c_zero=0 rows', r[3], '| pending rows', r[4])
    r = c.execute("select attname, atthasmissing, attmissingval::text from pg_attribute where attrelid = 't'::regclass and attnum > 0 and attname like 'c_%' order by attnum").fetchall()
    for row in r:
        print('pg_attribute', row)
    # does the stored missing value survive a later rewrite? (after the int->bigint rewrite above, missing values were materialized)
    c.execute('drop table t')
