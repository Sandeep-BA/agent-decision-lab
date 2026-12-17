"""Probe how DuckDB types hive partition values. Author: Sandeep Belgavi. Synthetic data only."""
import json, shutil, sys
from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parent / 'data'
out = {'duckdb': duckdb.__version__}


def write(base, parts, rows):
    p = ROOT / base
    for k, v in parts:
        p = p / f'{k}={v}'
    p.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    con.execute(f"COPY (SELECT * FROM (VALUES {rows}) t(order_id, amount)) TO '{(p / 'part-0.parquet').as_posix()}' (FORMAT parquet)")


def q(sql):
    con = duckdb.connect()
    try:
        rel = con.sql(sql)
        return {'columns': list(zip(rel.columns, [str(t) for t in rel.types])), 'rows': [list(map(str, r)) for r in rel.fetchall()]}
    except Exception as e:
        return {'error': type(e).__name__ + ': ' + str(e).splitlines()[0][:200]}


shutil.rmtree(ROOT, ignore_errors=True)
# dataset A: store codes with leading zeros, ISO dates
write('a', [('store', '007'), ('day', '2026-12-01')], "(1, 12.5), (2, 8.0)")
write('a', [('store', '010'), ('day', '2026-12-01')], "(3, 20.0)")
write('a', [('store', '7'), ('day', '2026-12-02')], "(4, 5.0)")
A = (ROOT / 'a').as_posix() + '/**/*.parquet'
out['a_default'] = q(f"SELECT store, day, count(*) n FROM read_parquet('{A}', hive_partitioning=true) GROUP BY ALL ORDER BY ALL")
out['a_filter_string'] = q(f"SELECT count(*) FROM read_parquet('{A}', hive_partitioning=true) WHERE store='007'")
out['a_filter_int'] = q(f"SELECT count(*) FROM read_parquet('{A}', hive_partitioning=true) WHERE store=7")
out['a_hive_types'] = q(f"SELECT store, day, count(*) n FROM read_parquet('{A}', hive_partitioning=true, hive_types={{'store': VARCHAR}}) GROUP BY ALL ORDER BY ALL")
out['a_no_autocast'] = q(f"SELECT store, day, count(*) n FROM read_parquet('{A}', hive_partitioning=true, hive_types_autocast=false) GROUP BY ALL ORDER BY ALL")
out['a_filename'] = q(f"SELECT store, regexp_extract(filename, 'store=([^/\\\\]+)', 1) AS raw, count(*) n FROM read_parquet('{A}', hive_partitioning=true, filename=true) GROUP BY ALL ORDER BY ALL")
# dataset B: one new non-numeric partition flips the inferred type
write('b', [('store', '007')], "(1, 1.0)")
write('b', [('store', '010')], "(2, 2.0)")
B = (ROOT / 'b').as_posix() + '/**/*.parquet'
out['b_before'] = q(f"SELECT store, count(*) n FROM read_parquet('{B}', hive_partitioning=true) GROUP BY ALL ORDER BY ALL")
write('b', [('store', 'K12')], "(3, 3.0)")
out['b_after'] = q(f"SELECT store, count(*) n FROM read_parquet('{B}', hive_partitioning=true) GROUP BY ALL ORDER BY ALL")
out['b_after_filter_int'] = q(f"SELECT count(*) FROM read_parquet('{B}', hive_partitioning=true) WHERE store=7")
# dataset C: a value column also present in the file
p = ROOT / 'c' / 'store=007'
p.mkdir(parents=True, exist_ok=True)
duckdb.connect().execute(f"COPY (SELECT 1 AS order_id, '0007' AS store) TO '{(p / 'part-0.parquet').as_posix()}' (FORMAT parquet)")
C = (ROOT / 'c').as_posix() + '/**/*.parquet'
out['c_both'] = q(f"SELECT * FROM read_parquet('{C}', hive_partitioning=true)")
out['c_no_hive'] = q(f"SELECT * FROM read_parquet('{C}', hive_partitioning=false)")
# dataset D: hive default partition marker and url-encoded value
write('d', [('category', '__HIVE_DEFAULT_PARTITION__')], "(1, 1.0)")
write('d', [('category', 'sci%2Dfi')], "(2, 2.0)")
write('d', [('category', 'history')], "(3, 3.0)")
D = (ROOT / 'd').as_posix() + '/**/*.parquet'
out['d_default'] = q(f"SELECT category, category IS NULL AS is_null, count(*) n FROM read_parquet('{D}', hive_partitioning=true) GROUP BY ALL ORDER BY ALL")
# dataset E: a date-like string and a numeric-looking ISBN
write('e', [('isbn', '0451526538'), ('ym', '2026-12')], "(1, 1.0)")
E = (ROOT / 'e').as_posix() + '/**/*.parquet'
out['e_default'] = q(f"SELECT isbn, ym FROM read_parquet('{E}', hive_partitioning=true)")
print(json.dumps(out, indent=1))
