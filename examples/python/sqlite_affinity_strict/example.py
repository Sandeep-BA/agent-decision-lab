"""Author: Sandeep Belgavi. SQLite type affinity and STRICT tables, measured with the sqlite3 module.

Synthetic order lines for Belgavi's Book Store. Run: python example.py (prints JSON).
"""
import json, sqlite3


def probe():

    con = sqlite3.connect(':memory:')
    out = {'sqlite': sqlite3.sqlite_version}
    con.execute('CREATE TABLE orders (order_no INTEGER, qty INTEGER, sku TEXT, price NUMERIC, note BLOB)')
    rows = [('1001', '2', 1001, '12.50', 'x'), (1002, 'two', '1002', '12.5', 'y'), ('01003', ' 3', 'B-7', '1e2', None),
            ('1004.0', '4.5', 7.0, 'abc', 5)]
    con.executemany('INSERT INTO orders VALUES (?,?,?,?,?)', rows)
    out['stored'] = [list(r) for r in con.execute(
        'SELECT order_no, typeof(order_no), qty, typeof(qty), sku, typeof(sku), price, typeof(price) FROM orders')]
    out['where_qty_eq_2_text'] = con.execute("SELECT count(*) FROM orders WHERE qty = '2'").fetchone()[0]
    out['where_sku_eq_1001_int'] = con.execute('SELECT count(*) FROM orders WHERE sku = 1001').fetchone()[0]
    out['sum_qty'] = con.execute('SELECT sum(qty), total(qty) FROM orders').fetchone()
    out['order_by_qty'] = [r[0] for r in con.execute('SELECT qty FROM orders ORDER BY qty')]
    out['max_order_no'] = con.execute('SELECT max(order_no) FROM orders').fetchone()[0]
    # Expression without a column: no affinity is applied to either side.
    out['literal_compare'] = con.execute("SELECT 2 = '2', '10' < '9', 10 < 9").fetchone()
    # CAST and an explicit check constraint on a non-STRICT table.
    con.execute("CREATE TABLE checked (qty INTEGER CHECK (typeof(qty) = 'integer'))")
    errs = {}
    for v in (3, '3', 'three', 3.0, 3.5):
        try:
            con.execute('INSERT INTO checked VALUES (?)', (v,))
            errs[repr(v)] = 'accepted'
        except sqlite3.Error as e:
            errs[repr(v)] = type(e).__name__ + ': ' + str(e)
    out['check_typeof'] = errs
    # STRICT table (SQLite 3.37.0+).
    con.execute('CREATE TABLE orders_strict (order_no INTEGER, qty INTEGER, sku TEXT, price REAL, note ANY) STRICT')
    res = {}
    for label, row in [('int text digits', ('1001', '2', 'A-1', '12.5', 'x')), ('qty word', (1, 'two', 'A', 1.0, None)),
                       ('qty 4.5', (1, 4.5, 'A', 1.0, None)), ('qty 4.0', (1, 4.0, 'A', 1.0, None)),
                       ('sku int', (1, 1, 1001, 1.0, None)), ('price text 1e2', (1, 1, 'A', '1e2', None))]:
        try:
            con.execute('INSERT INTO orders_strict VALUES (?,?,?,?,?)', row)
            r = con.execute('SELECT order_no, typeof(order_no), qty, typeof(qty), sku, typeof(sku), price, typeof(price) FROM orders_strict ORDER BY rowid DESC LIMIT 1').fetchone()
            res[label] = ['accepted'] + list(r)
        except sqlite3.Error as e:
            res[label] = [type(e).__name__ + ': ' + str(e)]
    out['strict'] = res
    try:
        con.execute('CREATE TABLE bad (d DATETIME) STRICT')
        out['strict_datetime'] = 'accepted'
    except sqlite3.Error as e:
        out['strict_datetime'] = type(e).__name__ + ': ' + str(e)
    return out


if __name__ == '__main__':
    print(json.dumps(probe(), indent=1, default=str))
