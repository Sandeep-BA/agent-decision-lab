"""Which parent operations block a child insert? Author: Sandeep Belgavi.

Needs a disposable PostgreSQL database in DATABASE_URL. The script drops and recreates two tables in schema fk_lab.
"""
import os
import time

import psycopg

URL = os.environ.get('DATABASE_URL', '')
SETUP = """
drop schema if exists fk_lab cascade;
create schema fk_lab;
create table fk_lab.orders(id int primary key, code text not null unique, status text not null, note_count int not null default 0);
create table fk_lab.returns(id int generated always as identity primary key, order_id int not null references fk_lab.orders(id), reason text);
insert into fk_lab.orders values (1, 'BK-1', 'paid', 0), (2, 'BK-2', 'paid', 0);
"""
PARENT = [
    ('update status', "update fk_lab.orders set status = 'packed' where id = 1"),
    ('update id to the same value', 'update fk_lab.orders set id = 1 where id = 1'),
    ('update unique code to a new value', "update fk_lab.orders set code = 'BK-1a' where id = 1"),
    ('update id to a new value', 'update fk_lab.orders set id = 11 where id = 1'),
    ('delete', 'delete from fk_lab.orders where id = 1'),
    ('select for key share', 'select 1 from fk_lab.orders where id = 1 for key share'),
    ('select for share', 'select 1 from fk_lab.orders where id = 1 for share'),
    ('select for no key update', 'select 1 from fk_lab.orders where id = 1 for no key update'),
    ('select for update', 'select 1 from fk_lab.orders where id = 1 for update'),
]
CHILD = "insert into fk_lab.returns(order_id, reason) values (1, 'torn cover')"


def connect():
    c = psycopg.connect(URL)
    c.execute("set lock_timeout = '400ms'")
    c.commit()
    return c


def reset():
    with psycopg.connect(URL, autocommit=True) as c:
        c.execute(SETUP)


def second_waits(first, second):
    """Run first in an open transaction, then second in another session. True if second hits lock_timeout."""
    reset()
    a, b = connect(), connect()
    try:
        a.execute(first)
        try:
            b.execute(second)
            return False
        except psycopg.errors.LockNotAvailable:
            return True
    finally:
        for c in (a, b):
            c.rollback()
            c.close()


def matrix():
    return [(name, second_waits(sql, CHILD), second_waits(CHILD, sql)) for name, sql in PARENT]


def two_writers(lock_sql):
    """Two sessions each insert a child row, then lock or update the shared parent. Returns the outcome."""
    reset()
    a, b = psycopg.connect(URL), psycopg.connect(URL)
    import threading
    out = {}
    barrier = threading.Barrier(2)

    def run(name, c):
        try:
            c.execute(CHILD)
            barrier.wait()
            c.execute(lock_sql)
            time.sleep(0.2)
            c.commit()
            out[name] = 'committed'
        except psycopg.errors.DeadlockDetected:
            c.rollback()
            out[name] = 'deadlock'
    ts = [threading.Thread(target=run, args=x) for x in (('a', a), ('b', b))]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    a.close()
    b.close()
    return sorted(out.values())


def main():
    with psycopg.connect(URL) as c:
        print(c.execute('show server_version').fetchone()[0])
    print(f"{'parent operation':36}{'child insert waits':>20}{'waits for child insert':>25}")
    for name, first, second in matrix():
        print(f"{name:36}{'yes' if first else 'no':>20}{'yes' if second else 'no':>25}")
    print('both insert a child, then SELECT FOR UPDATE the parent:', two_writers('select 1 from fk_lab.orders where id = 1 for update'))
    print('both insert a child, then SELECT FOR NO KEY UPDATE:   ', two_writers('select 1 from fk_lab.orders where id = 1 for no key update'))
    print('both insert a child, then UPDATE a counter:           ', two_writers('update fk_lab.orders set note_count = note_count + 1 where id = 1'))


if __name__ == '__main__':
    main()
