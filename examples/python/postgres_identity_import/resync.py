"""Generate the statement that moves an identity column's sequence past the imported ids.

Author: Sandeep Belgavi. Companion to *PostgreSQL Identity Columns After an Import With Explicit IDs*.
Standard library only; it prints SQL and runs nothing.
"""
import re
import sys

IDENT = re.compile(r'^[a-z_][a-z0-9_]{0,62}$')


def ident(name):
    if not IDENT.match(name):
        raise ValueError(f'unsafe identifier: {name!r}')
    return name


def resync_sql(table, column='id', schema='public'):
    """setval with is_called=false: the next value is max+1, and 1 on an empty table."""
    t, c, s = ident(table), ident(column), ident(schema)
    return (f"SELECT setval(pg_get_serial_sequence('{s}.{t}', '{c}'), "
            f"COALESCE((SELECT max({c}) FROM {s}.{t}), 0) + 1, false);")


def sequence_name_sql(table, column='id', schema='public'):
    t, c, s = ident(table), ident(column), ident(schema)
    return f"SELECT pg_get_serial_sequence('{s}.{t}', '{c}');"


def check_sql(sequence, table, column='id', schema='public'):
    """Sequence state next to the table maximum. The next value is last_value + 1 when is_called, else last_value."""
    sch, seq = sequence.split('.', 1)
    ident(sch), ident(seq), ident(table), ident(column), ident(schema)
    return f"SELECT last_value, is_called, (SELECT max({column}) FROM {schema}.{table}) AS max_id FROM {sch}.{seq};"


if __name__ == '__main__':
    table = sys.argv[1] if len(sys.argv) > 1 else 'book_order'
    print(resync_sql(table))
    print(sequence_name_sql(table))
    print(check_sql('public.' + table + '_id_seq', table))
