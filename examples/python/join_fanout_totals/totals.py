"""Totals per order from two child tables, wrong and right. Author: Sandeep Belgavi.

Runs on SQLite (standard library). With DATABASE_URL set it also runs on that PostgreSQL database in temporary tables.
"""
import os
import sqlite3

SCHEMA = [
    'create temp table orders(id int primary key, customer text)',
    'create temp table lines(id int primary key, order_id int, cents int)',
    'create temp table payments(id int primary key, order_id int, cents int)',
]
ORDERS = [(1, 'Dinky'), (2, 'Hansini'), (3, 'Tanishka'), (4, 'Jenya')]
LINES = [(1, 1, 1200), (2, 1, 800), (3, 1, 500), (4, 2, 900), (5, 2, 900), (6, 3, 700), (7, 4, 1500)]
PAYMENTS = [(1, 1, 1250), (2, 1, 1250), (3, 2, 1800), (4, 4, 1000), (5, 4, 500)]   # order 3 is not paid yet

QUERIES = {
    'two joins': '''select o.id, sum(l.cents), sum(p.cents) from orders o
        join lines l on l.order_id = o.id join payments p on p.order_id = o.id group by o.id order by o.id''',
    'left joins': '''select o.id, sum(l.cents), sum(p.cents) from orders o
        left join lines l on l.order_id = o.id left join payments p on p.order_id = o.id group by o.id order by o.id''',
    'sum(distinct)': '''select o.id, sum(distinct l.cents), sum(distinct p.cents) from orders o
        left join lines l on l.order_id = o.id left join payments p on p.order_id = o.id group by o.id order by o.id''',
    'aggregate first': '''select o.id, coalesce(l.cents, 0), coalesce(p.cents, 0) from orders o
        left join (select order_id, sum(cents) cents from lines group by order_id) l on l.order_id = o.id
        left join (select order_id, sum(cents) cents from payments group by order_id) p on p.order_id = o.id order by o.id''',
    'union all': '''select order_id, sum(line), sum(paid) from (
        select order_id, cents line, 0 paid from lines union all
        select order_id, 0, cents from payments) x group by order_id order by order_id''',
}
FANOUT = '''select o.id, count(*) n, count(distinct l.id) lines, count(distinct p.id) payments from orders o
    left join lines l on l.order_id = o.id left join payments p on p.order_id = o.id group by o.id
    having count(*) > count(distinct l.id) and count(distinct l.id) > 0
        or count(*) > count(distinct p.id) and count(distinct p.id) > 0 order by o.id'''


def truth():
    add = lambda rows, o: sum(c for _, i, c in rows if i == o)
    return [(o, add(LINES, o), add(PAYMENTS, o)) for o, _ in ORDERS]


def run(execute):
    out = {}
    for name, sql in QUERIES.items():
        out[name] = [tuple(int(v) if v is not None else None for v in row) for row in execute(sql)]
    out['fan-out check'] = [tuple(row) for row in execute(FANOUT)]
    return out


def sqlite():
    db = sqlite3.connect(':memory:')
    for s in SCHEMA:
        db.execute(s)
    db.executemany('insert into orders values (?,?)', ORDERS)
    db.executemany('insert into lines values (?,?,?)', LINES)
    db.executemany('insert into payments values (?,?,?)', PAYMENTS)
    return run(lambda q: db.execute(q).fetchall())


def postgres(url):
    import psycopg
    with psycopg.connect(url) as c:
        for s in SCHEMA:
            c.execute(s)
        cur = c.cursor()
        cur.executemany('insert into orders values (%s,%s)', ORDERS)
        cur.executemany('insert into lines values (%s,%s,%s)', LINES)
        cur.executemany('insert into payments values (%s,%s,%s)', PAYMENTS)
        result = run(lambda q: c.execute(q).fetchall())
        # One busy order: how many rows does the double join build before it adds them up?
        c.execute('create temp table big_l as select g id, 1 order_id, 100 cents from generate_series(1, 2000) g')
        c.execute('create temp table big_p as select g id, 1 order_id, 100 cents from generate_series(1, 500) g')
        plan = c.execute('explain (analyze, costs off, timing off, buffers off, summary off) select sum(l.cents), sum(p.cents) from big_l l join big_p p using (order_id)').fetchall()
        result['plan'] = [r[0] for r in plan]
        c.rollback()
    return result


def main():
    print('order, lines total, paid total'); print('truth          ', truth())
    s = sqlite()
    for name, rows in s.items():
        print(f'{name:15}', rows)
    if os.environ.get('DATABASE_URL'):
        p = postgres(os.environ['DATABASE_URL'])
        plan = p.pop('plan')
        print('PostgreSQL gives the same rows:', p == s)
        print('\n'.join(plan))


if __name__ == '__main__':
    main()
