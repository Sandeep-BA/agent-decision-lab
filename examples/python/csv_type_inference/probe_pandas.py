"""Measure what pandas.read_csv does to identifier-like columns. Author: Sandeep Belgavi. Synthetic data only.
Requires pandas==3.1.1 (requirements-probe.txt). Prints two JSON documents; recorded-pandas-3.1.1.txt holds them.
"""
import io, json, sys
import pandas as pd

CSV = (
    "order_id,isbn,customer_code,region,qty,ref\n"
    "9007199254740993,0143127748,00412,NA,2,null\n"
    "9007199254740995,0306406152,00977,EU,,N/A\n"
    "9007199254740997,9780306406157,01200,null,1,ok\n"
)


def describe(df):
    return {c: {'dtype': str(df[c].dtype), 'values': [None if pd.isna(v) else (v.item() if hasattr(v, 'item') else v) for v in df[c]]} for c in df.columns}


def run(label, **kw):
    df = pd.read_csv(io.StringIO(CSV), **kw)
    return {'label': label, 'kwargs': {k: str(v) for k, v in kw.items()}, 'columns': describe(df)}


out = {'pandas': pd.__version__, 'python': sys.version.split()[0], 'cases': [
    run('defaults'),
    run('dtype_str', dtype=str),
    run('dtype_str_no_default_na', dtype=str, keep_default_na=False, na_values=['']),
    run('typed_contract', dtype={'order_id': 'string', 'isbn': 'string', 'customer_code': 'string', 'region': 'string', 'ref': 'string', 'qty': 'Int64'},
        keep_default_na=False, na_values={'qty': ['']}),
]}
# What the float column did to the large ids
d = out['cases'][0]['columns']['order_id']
out['order_id_default_exact'] = [str(v) for v in d['values']]
print(json.dumps(out, indent=1, default=str))

CSV2 = "parent_order_id,qty\n9007199254740993,1\n,2\n9007199254740995,3\n"
df2 = pd.read_csv(io.StringIO(CSV2))
df3 = pd.read_csv(io.StringIO(CSV2), dtype={'parent_order_id': 'Int64'})
print(json.dumps({'blank_in_long_id_default': {'dtype': str(df2['parent_order_id'].dtype), 'as_int': [None if pd.isna(v) else int(v) for v in df2['parent_order_id']], 'repr': [repr(v) for v in df2['parent_order_id']]},
                  'blank_in_long_id_Int64': {'dtype': str(df3['parent_order_id'].dtype), 'values': [None if pd.isna(v) else int(v) for v in df3['parent_order_id']]}}, indent=1))
