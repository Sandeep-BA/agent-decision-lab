"""Which indexes can a PostgreSQL LIKE 'prefix%' query use under a non-C collation? Author: Sandeep Belgavi.

Needs a running PostgreSQL (recorded on 18.4 with an ICU en-US default collation) and psycopg 3.
Set LIKE_PROBE_DSN (see .env.example). Creates and drops its own schema; synthetic book titles only.
Prints JSON: for each index setup and query, the top plan node with enable_seqscan on and off.
"""
import json, os, sys
import psycopg

DSN = os.environ.get('LIKE_PROBE_DSN', 'host=127.0.0.1 port=55437 user=probe dbname=postgres')
WORDS = ['Garden', 'River', 'Lantern', 'Harbour', 'Orchard', 'Meadow', 'Compass', 'Atlas', 'Beacon', 'Cedar']
QUERIES = {
    'like_prefix': "SELECT id FROM book WHERE title LIKE 'The Garden of River%'",
    'like_prefix_collate_c': "SELECT id FROM book WHERE title COLLATE \"C\" LIKE 'The Garden of River%'",
    'starts_with_operator': "SELECT id FROM book WHERE title ^@ 'The Garden of River'",
    'order_by_limit': 'SELECT id FROM book ORDER BY title LIMIT 20',
    'range_ge_lt': "SELECT id FROM book WHERE title >= 'The Garden of River' AND title < 'The Garden of Riverz'",
    'ilike_prefix': "SELECT id FROM book WHERE title ILIKE 'the garden of river%'",
}
SETUPS = {
    'default_btree': 'CREATE INDEX book_title ON book (title)',
    'text_pattern_ops': 'CREATE INDEX book_title ON book (title text_pattern_ops)',
    'collate_c_btree': 'CREATE INDEX book_title ON book (title COLLATE "C")',
    'default_plus_pattern_ops': 'CREATE INDEX book_title ON book (title); CREATE INDEX book_title_prefix ON book (title text_pattern_ops)',
}


def top_node(cur, sql, seqscan):
    cur.execute('SET enable_seqscan = ' + ('on' if seqscan else 'off'))
    cur.execute('EXPLAIN (FORMAT JSON) ' + sql)
    plan = cur.fetchone()[0][0]['Plan']
    node = plan
    while node.get('Node Type') in ('Limit', 'Gather', 'Gather Merge', 'Sort') and node.get('Plans'):
        if node['Node Type'] == 'Sort':
            return 'Sort over ' + node['Plans'][0]['Node Type']
        node = node['Plans'][0]
    name = node['Node Type']
    if node.get('Index Name'):
        name += ' using ' + node['Index Name']
    if name == 'Bitmap Heap Scan' and node.get('Plans'):
        name += ' (' + node['Plans'][0]['Node Type'] + ')'
    return name


def main():
    out = {'queries': QUERIES, 'results': {}}
    with psycopg.connect(DSN, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute('SHOW server_version'); out['server_version'] = cur.fetchone()[0]
        cur.execute("SELECT datlocprovider, datlocale, datcollate FROM pg_database WHERE datname = current_database()")
        out['database_collation'] = dict(zip(['provider', 'locale', 'datcollate'], cur.fetchone()))
        cur.execute('DROP SCHEMA IF EXISTS like_probe CASCADE; CREATE SCHEMA like_probe; SET search_path = like_probe')
        cur.execute('CREATE TABLE book (id int PRIMARY KEY, title text NOT NULL)')
        rows = [(i, f'The {WORDS[i % 10]} of {WORDS[(i // 10) % 10]} {i}') for i in range(200_000)]
        with cur.copy('COPY book (id, title) FROM STDIN') as cp:
            for r in rows:
                cp.write_row(r)
        cur.execute('ANALYZE book')
        cur.execute("SELECT count(*) FROM book WHERE title LIKE 'The Garden of River%'")
        out['matching_rows'] = cur.fetchone()[0]
        for setup, ddl in SETUPS.items():
            cur.execute('DROP INDEX IF EXISTS book_title; DROP INDEX IF EXISTS book_title_prefix')
            cur.execute(ddl)
            cur.execute('ANALYZE book')
            out['results'][setup] = {q: {'seqscan_on': top_node(cur, sql, True), 'seqscan_off': top_node(cur, sql, False)} for q, sql in QUERIES.items()}
        cur.execute('DROP SCHEMA like_probe CASCADE')
    json.dump(out, sys.stdout, indent=2)
    print()


if __name__ == '__main__':
    main()
