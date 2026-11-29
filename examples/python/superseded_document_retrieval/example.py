"""Author: Sandeep Belgavi. Retrieve the policy version that applies, not the most similar text.

Original teaching example on a synthetic policy corpus of the fictional Belgavi's Book Store. Each
chunk carries a document id, a version, valid_from and valid_to dates. The retriever is a small
bag-of-words cosine scorer (standard library only) so the effect of metadata is easy to see; the same
filters apply in front of any vector index.
"""
from __future__ import annotations

import json
import math
import re
import sys
from collections import Counter
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
STOP = set('a an and are be by can do for from how i if in is it its my of on or the to was what when with within you your'.split())


def tokens(text: str) -> list[str]:
    return [t for t in re.findall(r'[a-z0-9]+', text.lower()) if t not in STOP]


def cosine(a: Counter, b: Counter) -> float:
    dot = sum(a[t] * b[t] for t in a)
    na = math.sqrt(sum(v * v for v in a.values()))
    nb = math.sqrt(sum(v * v for v in b.values()))
    return dot / (na * nb) if na and nb else 0.0


def valid_on(chunk: dict, day: date) -> bool:
    start = date.fromisoformat(chunk['valid_from'])
    end = date.fromisoformat(chunk['valid_to']) if chunk.get('valid_to') else None
    return start <= day and (end is None or day < end)


def retrieve(chunks: list[dict], question: str, strategy: str, today: date, as_of: date | None = None, k: int = 1):
    q = Counter(tokens(question))
    scored = []
    for c in chunks:
        s = cosine(q, Counter(tokens(c['text'])))
        if strategy == 'similarity':
            pass
        elif strategy == 'current_only':
            if not valid_on(c, today):
                continue
        elif strategy == 'demote_superseded':
            if not valid_on(c, today):
                s *= 0.5
        elif strategy == 'as_of':
            if not valid_on(c, as_of or today):
                continue
        else:
            raise ValueError(f'unknown strategy {strategy}')
        scored.append((round(s, 6), c['id']))
    scored.sort(key=lambda x: (-x[0], x[1]))
    by_id = {c['id']: c for c in chunks}
    return [by_id[i] for _, i in scored[:k]]


def evaluate(corpus: list[dict], questions: list[dict], strategy: str, today: date) -> dict:
    correct, stale, rows = 0, 0, []
    for q in questions:
        as_of = date.fromisoformat(q['as_of']) if q.get('as_of') else None
        top = retrieve(corpus, q['question'], strategy, today, as_of)
        got = top[0]['id'] if top else None
        ok = got == q['expected']
        correct += ok
        if not ok and got and got.split('@')[0] == q['expected'].split('@')[0]:
            stale += 1
        rows.append({'question': q['id'], 'expected': q['expected'], 'retrieved': got, 'correct': ok})
    return {'strategy': strategy, 'correct': correct, 'wrong_version': stale, 'questions': len(questions), 'rows': rows}


def load():
    data = json.loads((HERE / 'corpus.json').read_text(encoding='utf-8'))
    return data['chunks'], data['questions'], date.fromisoformat(data['today'])


def main(argv: list[str]) -> int:
    chunks, questions, today = load()
    report = {}
    for strategy in ('similarity', 'demote_superseded', 'current_only', 'as_of'):
        r = evaluate(chunks, questions, strategy, today)
        report[strategy] = {k: r[k] for k in ('correct', 'wrong_version', 'questions')}
        print(strategy, report[strategy], [x['question'] for x in r['rows'] if not x['correct']])
    if '--write-expected' in argv:
        (HERE / 'expected.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
