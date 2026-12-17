"""Writer-side validator for hive partition directory names, plus a pinned-type reader. Author: Sandeep Belgavi.

bad_partitions() is standard library only. pinned_view_sql() returns the DuckDB SQL that reads a dataset with
explicit hive_types so that new directories cannot change a column's type.
"""
import re

RULES = {'store': re.compile(r'^[0-9]{3}$'), 'day': re.compile(r'^\d{4}-\d{2}-\d{2}$')}


def bad_partitions(paths, rules=RULES):
    bad = []
    for path in paths:
        for part in path.replace('\\', '/').split('/'):
            if '=' in part:
                key, value = part.split('=', 1)
                rule = rules.get(key)
                if rule and not rule.fullmatch(value):
                    bad.append((path, key, value))
    return bad


def pinned_view_sql(glob, types):
    if not types:
        raise ValueError('declare a type for every partition key')
    struct = ', '.join(f"'{k}': {v}" for k, v in types.items())
    return f"SELECT * FROM read_parquet('{glob}', hive_partitioning = true, hive_types = {{{struct}}})"


LAYOUT = [
    'orders/store=007/day=2026-12-01/part-0.parquet',
    'orders/store=010/day=2026-12-01/part-0.parquet',
    'orders/store=7/day=2026-12-02/part-0.parquet',
    'orders/store=10/day=2026-12-02/part-0.parquet',
    'orders/store=K12/day=2026-12-02/part-0.parquet',
    'orders/store=011/day=2026-12-2/part-0.parquet',
]

if __name__ == '__main__':
    for row in bad_partitions(LAYOUT):
        print(row)
    print(pinned_view_sql('lake/orders/**/*.parquet', {'store': 'VARCHAR', 'day': 'DATE'}))
