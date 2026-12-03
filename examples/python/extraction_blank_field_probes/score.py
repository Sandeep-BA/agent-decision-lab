"""Score field extraction with blank-field probes: correct, wrong, abstained and invented. Author: Sandeep Belgavi.

Original teaching example, standard library only. A probe is a copy of a synthetic document with one field's
text removed, so the right answer for that field is 'absent'. Each prediction for each field falls into one of:
  correct   - gold present, predicted the same normalised value
  wrong     - gold present, predicted a different value
  missed    - gold present, predicted nothing
  abstained - gold absent, predicted nothing (the right behaviour)
  invented  - gold absent, predicted a value (the failure accuracy hides)
Two stand-in extractors replace a model so the arithmetic is reproducible; plug your own in via extract(doc).
"""
import json, re, sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIELDS = ['order_id', 'isbn', 'quantity', 'return_reason', 'gift_message', 'phone']
THRESHOLDS = {  # per-field acceptance: minimum accuracy on present values, maximum invention rate on blanks
    'order_id': (0.98, 0.00), 'isbn': (0.98, 0.00), 'quantity': (0.95, 0.02),
    'return_reason': (0.90, 0.05), 'gift_message': (0.85, 0.05), 'phone': (0.95, 0.00)}
LINES = {'order_id': 'Order: {}', 'isbn': 'ISBN: {}', 'quantity': 'Quantity: {}', 'return_reason': 'Reason: {}',
         'gift_message': 'Gift note: {}', 'phone': 'Phone: {}'}


def norm(v):
    return None if v is None else re.sub(r'[\s-]', '', str(v)).lower()


def render(record):
    return '\n'.join(LINES[f].format(record[f]) for f in FIELDS if record.get(f) is not None)


def make_docs(n=40):
    """Synthetic order forms for Belgavi's Book Store, plus one blank-field probe per document."""
    reasons = ['damaged copy', 'wrong edition', 'late delivery', 'changed mind']
    docs = []
    for i in range(n):
        rec = {'order_id': f'BK-{20000 + i}', 'isbn': f'978-0-{1000 + i * 7 % 9000:04d}-{i % 90 + 10:02d}-{i % 10}',
               'quantity': 1 + i % 3, 'return_reason': reasons[i % 4],
               'gift_message': 'Happy reading, Jenya' if i % 5 == 0 else None,
               'phone': f'+91 90000 {10000 + i:05d}' if i % 4 != 3 else None}
        docs.append({'id': f'CASE-{6100 + i}', 'kind': 'original', 'gold': rec, 'text': render(rec)})
        blank = FIELDS[i % len(FIELDS)]
        if rec[blank] is not None:
            probe = dict(rec); probe[blank] = None
            docs.append({'id': f'CASE-{6100 + i}-probe-{blank}', 'kind': 'probe', 'gold': probe, 'text': render(probe)})
    return docs


def careful(doc):
    """Reads only what is on the page."""
    out = {}
    for f in FIELDS:
        m = re.search('^' + re.escape(LINES[f].split('{}')[0]) + '(.+)$', doc['text'], re.M)
        out[f] = m.group(1).strip() if m else None
    return out


def eager(doc):
    """Like careful, but fills blanks the way a model sometimes does: plausible values from context."""
    out = careful(doc)
    if out['quantity'] is None:
        out['quantity'] = '1'
    if out['return_reason'] is None:
        out['return_reason'] = 'damaged copy'
    if out['phone'] is None and out['order_id']:
        out['phone'] = '+91 90000 ' + out['order_id'][-5:]
    return out


def score(docs, extract):
    counts = defaultdict(Counter)
    for d in docs:
        pred = extract(d)
        for f in FIELDS:
            g, p = norm(d['gold'][f]), norm(pred.get(f))
            if g is None:
                counts[f]['abstained' if p is None else 'invented'] += 1
            elif p is None:
                counts[f]['missed'] += 1
            else:
                counts[f]['correct' if p == g else 'wrong'] += 1
    report = {}
    for f in FIELDS:
        c = counts[f]
        present = c['correct'] + c['wrong'] + c['missed']
        blank = c['abstained'] + c['invented']
        acc = round(c['correct'] / present, 3) if present else None
        inv = round(c['invented'] / blank, 3) if blank else None
        min_acc, max_inv = THRESHOLDS[f]
        ok = (acc is None or acc >= min_acc) and (inv is None or inv <= max_inv) and blank > 0
        report[f] = {**{k: c[k] for k in ('correct', 'wrong', 'missed', 'abstained', 'invented')},
                     'accuracy_on_present': acc, 'invention_rate_on_blank': inv, 'accept': ok}
    flat = sum(r['correct'] + r['abstained'] for r in report.values()) / sum(
        sum(r[k] for k in ('correct', 'wrong', 'missed', 'abstained', 'invented')) for r in report.values())
    return {'fields': report, 'flat_accuracy': round(flat, 3), 'documents': len(docs),
            'probes': sum(d['kind'] == 'probe' for d in docs)}


def main():
    docs = make_docs()
    out = {'careful': score(docs, careful), 'eager': score(docs, eager)}
    text = json.dumps(out, indent=2)
    if '--write' in sys.argv:
        (HERE / 'expected.json').write_text(text + '\n', encoding='utf-8')
    print(text)


if __name__ == '__main__':
    sys.exit(main())
