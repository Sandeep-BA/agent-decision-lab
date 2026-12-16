"""Fast-default bookkeeping: atthasmissing, a later SET DEFAULT, and rows inserted afterwards. Author: Sandeep Belgavi. Creates and drops its own table in the database named by PGURL; use a scratch database."""
import os, psycopg
with psycopg.connect(os.environ.get('PGURL', 'host=127.0.0.1 port=55416 user=probe dbname=postgres'), autocommit=True) as c:
    c.execute('drop table if exists u')
    c.execute('create table u (id int primary key)')
    c.execute('insert into u select generate_series(1, 5)')
    c.execute("alter table u add column priority int not null default 3")
    print('after add:', c.execute("select atthasmissing, attmissingval::text from pg_attribute where attrelid='u'::regclass and attname='priority'").fetchone())
    c.execute("alter table u alter column priority set default 5")
    c.execute('insert into u (id) values (6)')
    print('rows:', c.execute('select id, priority from u order by id').fetchall())
    print('after set default:', c.execute("select atthasmissing, attmissingval::text from pg_attribute where attrelid='u'::regclass and attname='priority'").fetchone())
    c.execute('vacuum full u')
    print('after vacuum full:', c.execute("select atthasmissing, attmissingval::text from pg_attribute where attrelid='u'::regclass and attname='priority'").fetchone())
    c.execute("alter table u add column created timestamptz default now()")
    print('now() missing value is one timestamp:', c.execute("select atthasmissing, attmissingval::text from pg_attribute where attrelid='u'::regclass and attname='created'").fetchone())
    print('provolatile:', c.execute("select proname, provolatile from pg_proc where proname in ('now','clock_timestamp','gen_random_uuid','random','statement_timestamp') order by proname").fetchall())
    c.execute('drop table u')
