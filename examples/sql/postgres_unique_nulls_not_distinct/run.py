"""Author: Sandeep Belgavi. Probe how NULL behaves in PostgreSQL unique constraints and ON CONFLICT.

Original teaching probe for a fictional Belgavi's Book Store gift-wrap table. Each scenario runs in its
own transaction against a disposable database, records the SQLSTATE or resulting rows, and the script
exits 1 if anything differs from expected.json. Use --record to rewrite expected.json from a run.
"""
import json
import os
import sys
from pathlib import Path

import psycopg

HERE = Path(__file__).resolve().parent
URL = os.environ.get('DATABASE_URL')


def scenario(conn, setup, steps):
    """Run setup, then each step; return a list of step outcomes. Always rolls back."""
    out = []
    try:
        with conn.transaction():
            with conn.cursor() as cur:
                cur.execute('DROP TABLE IF EXISTS gift_wrap')
                for sql in setup:
                    cur.execute(sql)
                for sql in steps:
                    cur.execute('SAVEPOINT s')
                    try:
                        cur.execute(sql)
                        if cur.description:
                            out.append({'ok': [list(r) for r in cur.fetchall()]})
                        else:
                            out.append({'ok': 'rowcount=%d' % cur.rowcount})
                        cur.execute('RELEASE SAVEPOINT s')
                    except psycopg.Error as e:
                        out.append({'sqlstate': e.sqlstate})
                        cur.execute('ROLLBACK TO SAVEPOINT s')
                raise psycopg.Rollback()
    except psycopg.Rollback:
        pass
    return out


PLAIN = 'CREATE TABLE gift_wrap (order_id int NOT NULL, line_no int NOT NULL, voucher text, UNIQUE (order_id, voucher))'
NND = 'CREATE TABLE gift_wrap (order_id int NOT NULL, line_no int NOT NULL, voucher text, UNIQUE NULLS NOT DISTINCT (order_id, voucher))'
NOKEY = 'CREATE TABLE gift_wrap (order_id int NOT NULL, line_no int NOT NULL, voucher text)'
COUNT = 'SELECT count(*) FROM gift_wrap'

SCENARIOS = {
    'plain_unique_two_nulls': ([PLAIN], [
        "INSERT INTO gift_wrap VALUES (5001, 1, NULL)",
        "INSERT INTO gift_wrap VALUES (5001, 2, NULL)",
        COUNT]),
    'plain_unique_two_equal_values': ([PLAIN], [
        "INSERT INTO gift_wrap VALUES (5001, 1, 'WRAP-10')",
        "INSERT INTO gift_wrap VALUES (5001, 2, 'WRAP-10')",
        COUNT]),
    'plain_on_conflict_do_nothing_null': ([PLAIN], [
        "INSERT INTO gift_wrap VALUES (5001, 1, NULL)",
        "INSERT INTO gift_wrap VALUES (5001, 2, NULL) ON CONFLICT (order_id, voucher) DO NOTHING",
        COUNT]),
    'nulls_not_distinct_two_nulls': ([NND], [
        "INSERT INTO gift_wrap VALUES (5001, 1, NULL)",
        "INSERT INTO gift_wrap VALUES (5001, 2, NULL)",
        COUNT]),
    'nulls_not_distinct_on_conflict_update': ([NND], [
        "INSERT INTO gift_wrap VALUES (5001, 1, NULL)",
        "INSERT INTO gift_wrap VALUES (5001, 2, NULL) ON CONFLICT (order_id, voucher) DO UPDATE SET line_no = EXCLUDED.line_no RETURNING order_id, line_no, voucher",
        COUNT]),
    'add_constraint_over_existing_duplicates': ([NOKEY,
        "INSERT INTO gift_wrap VALUES (5001, 1, NULL), (5001, 2, NULL), (5002, 1, 'WRAP-10')"], [
        "SELECT order_id, voucher, count(*) FROM gift_wrap GROUP BY order_id, voucher HAVING count(*) > 1 ORDER BY 1",
        "ALTER TABLE gift_wrap ADD CONSTRAINT gift_wrap_order_voucher UNIQUE NULLS NOT DISTINCT (order_id, voucher)",
        "DELETE FROM gift_wrap a USING gift_wrap b WHERE a.order_id = b.order_id AND a.voucher IS NOT DISTINCT FROM b.voucher AND a.line_no > b.line_no",
        "ALTER TABLE gift_wrap ADD CONSTRAINT gift_wrap_order_voucher UNIQUE NULLS NOT DISTINCT (order_id, voucher)",
        COUNT]),
    'partial_index_for_null_case': ([PLAIN,
        "CREATE UNIQUE INDEX gift_wrap_one_unvouchered ON gift_wrap (order_id) WHERE voucher IS NULL"], [
        "INSERT INTO gift_wrap VALUES (5001, 1, NULL)",
        "INSERT INTO gift_wrap VALUES (5001, 2, NULL)",
        "INSERT INTO gift_wrap VALUES (5001, 3, NULL) ON CONFLICT (order_id) WHERE voucher IS NULL DO NOTHING",
        COUNT]),
    'coalesce_index_false_conflict': ([NOKEY,
        "CREATE UNIQUE INDEX gift_wrap_coalesce ON gift_wrap (order_id, coalesce(voucher, ''))"], [
        "INSERT INTO gift_wrap VALUES (5001, 1, NULL)",
        "INSERT INTO gift_wrap VALUES (5001, 2, '')",
        COUNT]),
    'constraint_using_prebuilt_index': ([NOKEY,
        "CREATE UNIQUE INDEX gift_wrap_nnd_idx ON gift_wrap (order_id, voucher) NULLS NOT DISTINCT"], [
        "ALTER TABLE gift_wrap ADD CONSTRAINT gift_wrap_order_voucher UNIQUE USING INDEX gift_wrap_nnd_idx",
        "SELECT conname, pg_get_constraintdef(c.oid) FROM pg_constraint c WHERE conrelid = 'gift_wrap'::regclass AND contype = 'u'",
        "INSERT INTO gift_wrap VALUES (5001, 1, NULL)",
        "INSERT INTO gift_wrap VALUES (5001, 2, NULL)"]),
    'catalog_finds_nullable_unique_columns': ([PLAIN,
        "CREATE TABLE gift_wrap_strict (order_id int NOT NULL, voucher text, UNIQUE NULLS NOT DISTINCT (order_id, voucher))"], [
        """SELECT c.relname, i.relname AS index_name, x.indnullsnotdistinct,
                  array_agg(a.attname ORDER BY a.attname) FILTER (WHERE NOT a.attnotnull) AS nullable_columns
             FROM pg_index x
             JOIN pg_class c ON c.oid = x.indrelid
             JOIN pg_class i ON i.oid = x.indexrelid
             JOIN pg_attribute a ON a.attrelid = c.oid AND a.attnum = ANY (x.indkey)
            WHERE x.indisunique AND NOT x.indisprimary AND c.relname IN ('gift_wrap', 'gift_wrap_strict')
            GROUP BY c.relname, i.relname, x.indnullsnotdistinct
           HAVING bool_or(NOT a.attnotnull)
            ORDER BY 1""",
        "DROP TABLE gift_wrap_strict"]),
}


def main():
    if not URL:
        print('Set DATABASE_URL to a disposable PostgreSQL 15+ database (see .env.example).')
        return 2
    with psycopg.connect(URL, autocommit=True) as conn:
        version = conn.execute('SHOW server_version').fetchone()[0]
        results = {name: scenario(conn, setup, steps) for name, (setup, steps) in SCENARIOS.items()}
    print(json.dumps({'server_version': version, 'results': results}, indent=1))
    expected_path = HERE / 'expected.json'
    if '--record' in sys.argv:
        expected_path.write_text(json.dumps(results, indent=1) + '\n', encoding='utf-8')
        print('recorded expected.json')
        return 0
    expected = json.loads(expected_path.read_text(encoding='utf-8'))
    mismatches = [n for n in expected if expected[n] != results.get(n)]
    print('mismatches:', len(mismatches), mismatches)
    return 1 if mismatches else 0


if __name__ == '__main__':
    sys.exit(main())
