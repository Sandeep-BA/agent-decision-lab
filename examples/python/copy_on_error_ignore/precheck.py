"""Predict what PostgreSQL 18 COPY ... (FORMAT csv, ON_ERROR ignore) does with each CSV row.

Author: Sandeep Belgavi. Standard library only. Table (see probe_pg.py):
  orders_in(order_ref text primary key, customer text not null,
            quantity int not null check (quantity > 0), ordered date not null, title varchar(12) not null)
ON_ERROR ignore skips only rows whose values cannot be converted to the column type. Framing errors
(wrong column count, unterminated quote) and constraint violations (NOT NULL, CHECK, unique) still abort
the whole COPY. This pre-check finds the aborting rows before the load, so they can be quarantined.
"""
import csv
import datetime
import io
import json
import sys

COLUMNS = ('order_ref', 'customer', 'quantity', 'ordered', 'title')


def convert_error(name, raw):
    """Return a type-conversion error for one field, or None."""
    if name == 'quantity':
        try:
            int(raw.strip())
        except ValueError:
            return 'not an integer'
    if name == 'ordered':
        try:
            datetime.date.fromisoformat(raw.strip())
        except ValueError:
            return 'invalid date'
    if name == 'title' and len(raw) > 12:
        return 'too long for varchar(12)'
    return None


def split_records(text):
    """Split CSV text into records, keeping the line number; an unterminated quote is a framing error."""
    out = []
    for n, line in enumerate(text.splitlines(), 1):
        if line.count('"') % 2:
            out.append((n, None, 'unterminated CSV quoted field'))
            continue
        fields = next(csv.reader([line], strict=True))
        # In PostgreSQL CSV an unquoted empty field is NULL; a quoted empty field is an empty string.
        nulls = [f == '' and not _quoted_empty(line, i) for i, f in enumerate(fields)]
        out.append((n, (fields, nulls), None))
    return out


def _quoted_empty(line, index):
    parts = line.split(',')
    return index < len(parts) and parts[index] == '""'


def classify(text, existing_keys=()):
    """Return one verdict per line: load, skip (with ON_ERROR ignore) or abort (whole COPY fails)."""
    seen = set(existing_keys)
    verdicts = []
    for n, rec, framing in split_records(text):
        if framing:
            verdicts.append({'line': n, 'verdict': 'abort', 'reason': framing})
            continue
        fields, nulls = rec
        if len(fields) > len(COLUMNS):
            verdicts.append({'line': n, 'verdict': 'abort', 'reason': 'extra data after last expected column'})
            continue
        if len(fields) < len(COLUMNS):
            verdicts.append({'line': n, 'verdict': 'abort', 'reason': f'missing data for column "{COLUMNS[len(fields)]}"'})
            continue
        conv = next(((c, e) for c, f, isnull in zip(COLUMNS, fields, nulls) if not isnull for e in [convert_error(c, f)] if e), None)
        if conv:
            verdicts.append({'line': n, 'verdict': 'skip', 'reason': f'{conv[1]} in column "{conv[0]}"'})
            continue
        null_col = next((c for c, isnull in zip(COLUMNS, nulls) if isnull), None)
        if null_col:
            verdicts.append({'line': n, 'verdict': 'abort', 'reason': f'null value in column "{null_col}" violates not-null constraint'})
            continue
        if int(fields[2]) <= 0:
            verdicts.append({'line': n, 'verdict': 'abort', 'reason': 'violates check constraint orders_in_quantity_check'})
            continue
        if fields[0] in seen:
            verdicts.append({'line': n, 'verdict': 'abort', 'reason': 'duplicate key value violates unique constraint orders_in_pkey'})
            continue
        seen.add(fields[0])
        verdicts.append({'line': n, 'verdict': 'load', 'reason': ''})
    return verdicts


def split_for_copy(text, existing_keys=()):
    """Return (lines safe to COPY with ON_ERROR ignore, quarantined lines with reasons)."""
    lines = text.splitlines()
    safe, quarantine = [], []
    for v in classify(text, existing_keys):
        (quarantine.append({**v, 'row': lines[v['line'] - 1]}) if v['verdict'] == 'abort' else safe.append(lines[v['line'] - 1]))
    return '\n'.join(safe) + ('\n' if safe else ''), quarantine


SAMPLE = """ORD-801,Geetha,2,2026-12-20,Atlas
ORD-802,Jenya,two,2026-12-20,Poems
ORD-803,Tanishka,1,2026-13-40,Garden
ORD-804,Dinky,1,2026-12-20,An extremely long title
ORD-805,Hansini,1,2026-12-20,Atlas,extra
ORD-806,Geetha,1,2026-12-20
ORD-807,,1,2026-12-20,Atlas
ORD-808,Jenya,0,2026-12-20,Atlas
ORD-801,Jenya,1,2026-12-20,Atlas
ORD-809,"Tanishka,1,2026-12-20,Atlas
ORD-810,Hansini,1,2026-12-21,Poems
"""


def main(argv):
    text = open(argv[0], encoding='utf-8').read() if argv else SAMPLE
    for v in classify(text):
        print(f"line {v['line']:>2}  {v['verdict']:<5}  {v['reason']}")
    safe, quarantine = split_for_copy(text)
    print(f'{len(safe.splitlines())} lines go to COPY, {len(quarantine)} quarantined')
    if argv[1:2] == ['--json']:
        print(json.dumps(quarantine, indent=1))


if __name__ == '__main__':
    main(sys.argv[1:])
