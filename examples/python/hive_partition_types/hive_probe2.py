"""Second DuckDB hive typing probe: when does a partition become numeric. Author: Sandeep Belgavi. Synthetic data only."""
import json, shutil
from pathlib import Path
import duckdb
R = Path(__file__).resolve().parent / 'data2'
shutil.rmtree(R, ignore_errors=True)
def w(base, k, v):
    p = R / base / f'{k}={v}'; p.mkdir(parents=True, exist_ok=True)
    duckdb.connect().execute(f"COPY (SELECT 1 AS order_id) TO '{(p/'part-0.parquet').as_posix()}' (FORMAT parquet)")
def q(base, extra='', where=''):
    g = (R / base).as_posix() + '/**/*.parquet'
    try:
        rel = duckdb.connect().sql(f"SELECT * EXCLUDE order_id FROM read_parquet('{g}', hive_partitioning=true{extra}) {where} ORDER BY ALL")
        return [str(t) for t in rel.types], [str(r[0]) for r in rel.fetchall()]
    except Exception as e:
        return str(e).splitlines()[0][:160]
out = {}
for v in ('7', '10'): w('f', 'store', v)
out['f_7_10'] = q('f')
out['f_7_10_where_text'] = q('f', where="WHERE store = '7'")
w('f', 'store', '007'); out['f_plus_007'] = q('f')
for v in ('1.5', '2'): w('g', 'price', v)
out['g_decimal'] = q('g')
for v in ('2026-12-01 10%3A00%3A00', '2026-12-02 11%3A30%3A00'): w('h', 'ts', v)
out['h_timestamp'] = q('h')
for v in ('true', 'false'): w('i', 'flag', v)
out['i_bool'] = q('i')
for v in ('99999999999999999999', '1'): w('j', 'big', v)
out['j_huge'] = q('j')
for v in ('7', '10'): w('k', 'store', v)
out['k_types_varchar'] = q('k', ", hive_types={'store': VARCHAR}")
out['k_types_int_bad'] = q('f', ", hive_types={'store': INTEGER}")
print(json.dumps(out, indent=0))
