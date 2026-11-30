"""Route identifier queries to an exact lookup before vector search. Author: Sandeep Belgavi.

Offline and deterministic: the router, an exact index over synthetic case notes, and a
summary of the recorded live embedding probe (recorded_live_output.json). Run: python example.py
"""
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
CASE = re.compile(r"\bCASE-\d{4}\b", re.I)
ISBN13 = re.compile(r"\b97[89][- ]?(?:\d[- ]?){9}\d\b")


def isbn13_ok(raw):
    d = [int(c) for c in raw if c.isdigit()]
    return len(d) == 13 and sum(x * (1 if i % 2 == 0 else 3) for i, x in enumerate(d)) % 10 == 0


def route(query):
    cases = [c.upper() for c in CASE.findall(query)]
    found = ISBN13.findall(query)
    isbns = ["".join(c for c in m if c.isdigit()) for m in found if isbn13_ok(m)]
    invalid = ["".join(c for c in m if c.isdigit()) for m in found if not isbn13_ok(m)]
    if cases or isbns:
        return {'mode': 'exact', 'case_ids': cases, 'isbns': isbns, 'invalid_isbns': invalid}
    if invalid:
        return {'mode': 'reject', 'invalid_isbns': invalid}
    return {'mode': 'vector'}


def build_index(cases):
    by_case, by_isbn = {}, {}
    for c, name, isbn, issue in cases:
        doc = f'{c}: customer {name} reports {issue} on book ISBN {isbn}. Return approved, refund to original payment.'
        by_case[c] = doc
        by_isbn.setdefault(isbn.replace('-', ''), []).append(c)
    return by_case, by_isbn


def answer(query, index):
    by_case, by_isbn = index
    r = route(query)
    if r['mode'] == 'exact':
        hits = list(r['case_ids']) + [c for i in r['isbns'] for c in by_isbn.get(i, [])]
        hits = [h for h in dict.fromkeys(hits) if h in by_case]
        return {'route': 'exact', 'cases': hits or None}
    return {'route': r['mode'], 'cases': None}


def summary():
    rec = json.loads((HERE / 'recorded_live_output.json').read_text(encoding='utf-8'))
    cases = json.loads((HERE / 'fixtures.json').read_text(encoding='utf-8'))['cases']
    index = build_index(cases)
    rows = [{'query': r['query'], 'expected': r['expected'], 'vector_top1': r['top1'], 'routed': answer(r['query'], index)['cases']} for r in rec['rows']]
    return {'model': rec['model'], 'pair_cosines': {f"{p['a']} vs {p['b']}": p['cosine'] for p in rec['pairs']},
            'vector_top1_correct': {'case': rec['case_queries_top1_correct'], 'isbn': rec['isbn_queries_top1_correct'], 'of_each': rec['case_queries']},
            'routed_correct': sum(r['routed'] == [r['expected']] for r in rows), 'queries': len(rows),
            'route_examples': {q: route(q) for q in ['Did case-1042 get its refund?', 'Which case is about ISBN 978-0-13-468599-1?',
                                                      'Which case is about ISBN 978-0-13-468599-7?', 'Customers asking about damaged covers']}}


if __name__ == '__main__':
    print(json.dumps(summary(), indent=1))
