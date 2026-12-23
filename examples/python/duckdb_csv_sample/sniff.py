"""What DuckDB's CSV sniffer does with a value it never sampled. Author: Sandeep Belgavi.

Writes synthetic book-order exports for Belgavi's Book Store into a temporary folder and
loads them with read_csv under several options. The odd value sits at a chosen row.
"""
import tempfile
from pathlib import Path

import duckdb

ROWS = 50_000


def write_export(folder, name, odd_row, odd_value, rows=ROWS):
    """order_id, store_ref, qty. store_ref is an integer except at odd_row."""
    p = Path(folder) / name
    with p.open('w', encoding='utf-8', newline='\n') as f:
        f.write('order_id,store_ref,qty\n')
        for i in range(1, rows + 1):
            ref = odd_value if i == odd_row else str(40000 + i)
            f.write(f'{i},{ref},{1 + i % 3}\n')
    return p.as_posix()


def load(path, **opts):
    con = duckdb.connect()
    args = ''.join(f', {k} = {v}' for k, v in opts.items())
    try:
        rel = con.sql(f"SELECT * FROM read_csv('{path}'{args})")
        types = dict(zip(rel.columns, [str(t) for t in rel.types]))
        rows = con.sql(f"SELECT count(*) FROM read_csv('{path}'{args})").fetchall()[0][0]
        odd = con.sql(f"SELECT store_ref FROM read_csv('{path}'{args}) WHERE order_id IN (30000, 50000) ORDER BY order_id").fetchall()
        return {'type': types['store_ref'], 'rows': rows, 'rows_30000_50000': [r[0] for r in odd]}
    except duckdb.Error as e:
        first = str(e).splitlines()[0]
        return {'error': type(e).__name__, 'message': first[:110]}


def scenarios(folder):
    late = write_export(folder, 'late_text.csv', 50_000, 'B-1007')
    early = write_export(folder, 'early_text.csv', 1_000, 'B-1007')
    zeros = write_export(folder, 'late_zeros.csv', 30_000, '0070031')
    return [
        ('text at row 50000, defaults', late, {}),
        ('text at row 1000, defaults', early, {}),
        ('text at row 50000, sample_size = -1', late, {'sample_size': -1}),
        ('text at row 50000, ignore_errors = true', late, {'ignore_errors': 'true'}),
        ("text at row 50000, types = {'store_ref': 'VARCHAR'}", late, {'types': "{'store_ref': 'VARCHAR'}"}),
        ('leading zeros at row 30000, defaults', zeros, {}),
        ("leading zeros at row 30000, types = {'store_ref': 'VARCHAR'}", zeros, {'types': "{'store_ref': 'VARCHAR'}"}),
    ]


def ignore_errors_by_columns(path):
    """With ignore_errors, is order 50000 still there? It depends on the columns the query reads."""
    con = duckdb.connect()
    src = f"read_csv('{path}', ignore_errors = true)"
    return {
        'count(*)': con.sql(f'SELECT count(*) FROM {src}').fetchall()[0][0],
        'count(store_ref)': con.sql(f'SELECT count(store_ref) FROM {src}').fetchall()[0][0],
        'order 50000, reading order_id': len(con.sql(f'SELECT order_id FROM {src} WHERE order_id = 50000').fetchall()),
        'order 50000, reading order_id and store_ref': len(con.sql(f'SELECT order_id, store_ref FROM {src} WHERE order_id = 50000').fetchall()),
    }


def rejects_by_query(path):
    """store_rejects = true keeps the skipped rows in the reject_errors table, for the columns the query read."""
    out = {}
    for label, sql in (('count(*)', 'SELECT count(*) FROM {src}'), ('count(store_ref)', 'SELECT count(store_ref) FROM {src}')):
        con = duckdb.connect()
        rows = con.sql(sql.format(src=f"read_csv('{path}', store_rejects = true)")).fetchall()[0][0]
        rejects = con.sql('SELECT line, column_name, error_type FROM reject_errors').fetchall()
        out[label] = {'rows': rows, 'rejects': rejects}
    return out


def load_into_table(path, declared):
    """CREATE TABLE AS reads every column, so the rejects table sees every failure."""
    con = duckdb.connect()
    cols = ", header = true, columns = {'order_id': 'BIGINT', 'store_ref': 'VARCHAR', 'qty': 'INTEGER'}" if declared else ''
    con.sql(f"CREATE TABLE orders AS SELECT * FROM read_csv('{path}'{cols}, store_rejects = true)")
    return {'rows': con.sql('SELECT count(*) FROM orders').fetchall()[0][0],
            'rejected': con.sql('SELECT count(*) FROM reject_errors').fetchall()[0][0]}


def main():
    print('duckdb', duckdb.__version__)
    with tempfile.TemporaryDirectory() as d:
        for label, path, opts in scenarios(d):
            print(f'{label:58} {load(path, **opts)}')
        print('ignore_errors, rows seen by query shape:', ignore_errors_by_columns(Path(d, 'late_text.csv').as_posix()))
        print('store_rejects, by query shape:', rejects_by_query(Path(d, 'late_text.csv').as_posix()))
        late = Path(d, 'late_text.csv').as_posix()
        print('table load, detected types:', load_into_table(late, False), 'declared columns:', load_into_table(late, True))


if __name__ == '__main__':
    main()
