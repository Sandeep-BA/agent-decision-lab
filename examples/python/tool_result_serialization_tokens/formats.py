"""Serialise one synthetic tool result six ways, count tokens, and check what each format preserves. Author: Sandeep Belgavi.

Token counts use tiktoken encodings (o200k_base and cl100k_base) over the exact text a tool would return. They are
measurements of those encodings only: a provider may wrap tool results in its own framing, and other model
families use other tokenizers, so re-measure with the tokenizer of the model you call before relying on a ratio.
No model is called, so nothing here measures whether a model reads one format more accurately than another.
"""
import csv
import io
import json

import tiktoken

ENCODINGS = ('o200k_base', 'cl100k_base')
SHORT = {'order_id': 'id', 'status': 's', 'placed_at': 't', 'total': 'amt', 'currency': 'cur', 'items': 'it',
         'customer_note': 'n', 'gift': 'g'}
COLUMNS = list(SHORT)
STATUSES = ['delivered', 'shipped', 'awaiting_stock', 'returned', 'refunded']
TITLES = ['The Monsoon Atlas', 'Paper Boats', 'A Short History of Tea', 'Night Trains', 'Garden of Numbers',
          'Letters From Hampi', 'The Quiet Kitchen', 'Rivers and Roads']
NOTES = [None, 'Leave with the neighbour', 'Gift wrap, no invoice in the box', '', 'Call before delivery, "after 5 pm"',
         None, 'Second copy, first was damaged', None]


def rows(n):
    """Deterministic synthetic order rows for Belgavi's Book Store (no randomness, so counts are reproducible)."""
    out = []
    for i in range(n):
        k = 1 + (i % 3)
        items = [{'isbn': f'978-0-00-{100000 + (i * 7 + j) % 900000:06d}-{(i + j) % 10}', 'title': TITLES[(i + j) % len(TITLES)], 'qty': 1 + (i + j) % 2}
                 for j in range(k)]
        out.append({'order_id': f'BB-{4100 + i}', 'status': STATUSES[i % len(STATUSES)],
                    'placed_at': f'2026-11-{1 + i % 18:02d}T{9 + i % 9:02d}:{(i * 7) % 60:02d}:00+05:30',
                    'total': round(199.0 + 37.5 * (i % 11) + 0.25 * k, 2), 'currency': 'INR', 'items': items,
                    'customer_note': NOTES[i % len(NOTES)], 'gift': i % 4 == 0})
    return out


def pretty_json(data):
    return json.dumps({'orders': data}, indent=2, ensure_ascii=False)


def compact_json(data):
    return json.dumps({'orders': data}, separators=(',', ':'), ensure_ascii=False)


def short_key_json(data):
    legend = {v: k for k, v in SHORT.items()}
    return json.dumps({'keys': legend, 'orders': [{SHORT[k]: v for k, v in r.items()} for r in data]}, separators=(',', ':'), ensure_ascii=False)


def columnar_json(data):
    return json.dumps({'columns': COLUMNS, 'rows': [[r[c] for c in COLUMNS] for r in data]}, separators=(',', ':'), ensure_ascii=False)


def csv_text(data):
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator='\n')
    w.writerow(COLUMNS)
    for r in data:
        w.writerow([';'.join(f"{it['isbn']}|{it['title']}|{it['qty']}" for it in r[c]) if c == 'items' else r[c] for c in COLUMNS])
    return buf.getvalue()


def kv_lines(data):
    lines = []
    for r in data:
        parts = [f'{c}={json.dumps(r[c], separators=(",", ":"), ensure_ascii=False)}' for c in COLUMNS]
        lines.append(' '.join(parts))
    return '\n'.join(lines)


FORMATS = {'pretty_json': pretty_json, 'compact_json': compact_json, 'short_key_json': short_key_json,
           'columnar_json': columnar_json, 'csv': csv_text, 'kv_lines': kv_lines}


def parse_back(fmt, text):
    """Recover rows from each format with a plain parser, to see what survives without extra conventions."""
    if fmt in ('pretty_json', 'compact_json'):
        return json.loads(text)['orders']
    if fmt == 'short_key_json':
        d = json.loads(text)
        return [{d['keys'][k]: v for k, v in r.items()} for r in d['orders']]
    if fmt == 'columnar_json':
        d = json.loads(text)
        return [dict(zip(d['columns'], r)) for r in d['rows']]
    if fmt == 'csv':
        return list(csv.DictReader(io.StringIO(text)))
    out = []
    for line in text.splitlines():
        r, rest = {}, line
        for c in COLUMNS:
            prefix = c + '='
            assert rest.startswith(prefix), (c, rest[:30])
            rest = rest[len(prefix):]
            dec, end = json.JSONDecoder().raw_decode(rest)
            r[c] = dec
            rest = rest[end:].lstrip(' ')
        out.append(r)
    return out


def fidelity(source, parsed):
    """Fields that differ after a plain round trip, as counts per field name."""
    diffs = {}
    for a, b in zip(source, parsed):
        for c in COLUMNS:
            if a[c] != b.get(c):
                diffs[c] = diffs.get(c, 0) + 1
    return diffs


def measure(n_rows):
    data = rows(n_rows)
    encs = {e: tiktoken.get_encoding(e) for e in ENCODINGS}
    out = {}
    for name, fn in FORMATS.items():
        text = fn(data)
        out[name] = {'chars': len(text), **{f'tokens_{e}': len(enc.encode(text)) for e, enc in encs.items()},
                     'fields_changed_by_round_trip': fidelity(data, parse_back(name, text))}
    base = out['pretty_json']['tokens_o200k_base']
    for v in out.values():
        v['o200k_vs_pretty_json_pct'] = round(100 * v['tokens_o200k_base'] / base, 1)
    return out
