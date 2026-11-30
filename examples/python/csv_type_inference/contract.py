"""Scan raw CSV text for values that type inference will change, and emit the explicit load contract to use instead.

Author: Sandeep Belgavi. Original teaching example; standard library only, synthetic Belgavi's Book Store export.
The risks it flags are the ones recorded-pandas-3.1.1.txt measured with pandas.read_csv defaults: leading zeros
dropped by integer inference, NA-like strings turned into missing values, and integers above 2**53 that become
float64 (and lose exactness) when the column also has a blank.
"""
import csv
import io
import json
import re

# pandas' default NA strings (read_csv documentation, na_values) that are plausible as real data.
DEFAULT_NA = {'', '#N/A', '#N/A N/A', '#NA', '-1.#IND', '-1.#QNAN', '-NaN', '-nan', '1.#IND', '1.#QNAN', '<NA>', 'N/A', 'NA',
              'NULL', 'NaN', 'None', 'n/a', 'nan', 'null'}
INT = re.compile(r'^[+-]?\d+$')
EXACT_FLOAT_LIMIT = 2 ** 53


def scan(text):
    rows = list(csv.DictReader(io.StringIO(text)))
    cols = rows[0].keys() if rows else []
    report = {}
    for c in cols:
        vals = [r[c] for r in rows]
        nonblank = [v for v in vals if v != '']
        risks = []
        zeros = [v for v in nonblank if INT.match(v) and len(v.lstrip('+-')) > 1 and v.lstrip('+-').startswith('0')]
        if zeros:
            risks.append(f'leading zeros in {len(zeros)} values (for example {zeros[0]}) would be dropped by integer inference')
        na_like = sorted({v for v in nonblank if v in DEFAULT_NA})
        if na_like:
            risks.append('values ' + ', '.join(na_like) + ' are default NA strings and would load as missing')
        big = [v for v in nonblank if INT.match(v) and abs(int(v)) > EXACT_FLOAT_LIMIT]
        blanks = len(vals) - len(nonblank)
        if big and blanks:
            risks.append(f'{len(big)} integers above 2**53 with {blanks} blank(s): the column would become float64 and lose exactness')
        all_int = bool(nonblank) and all(INT.match(v) for v in nonblank)
        if zeros or (big and blanks) or not all_int:
            kind = 'string'
        elif blanks:
            kind = 'Int64'
        else:
            kind = 'int64'
        report[c] = {'risks': risks, 'dtype': kind, 'blank_is_missing': blanks > 0}
    return report


def contract(report):
    """read_csv keyword arguments that load exactly what the file says."""
    return {'dtype': {c: r['dtype'] for c, r in report.items()}, 'keep_default_na': False,
            'na_values': {c: [''] for c, r in report.items() if r['blank_is_missing']}}


SAMPLE = ('order_id,isbn,customer_code,region,qty,ref,parent_order_id\n'
          '9007199254740993,0143127748,00412,NA,2,null,9007199254740993\n'
          '9007199254740995,0306406152,00977,EU,,N/A,\n'
          '9007199254740997,9780306406157,01200,null,1,ok,9007199254740995\n')


def build():
    r = scan(SAMPLE)
    return {'report': r, 'contract': contract(r)}


if __name__ == '__main__':
    print(json.dumps(build(), indent=1))
