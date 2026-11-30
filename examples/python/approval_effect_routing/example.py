"""Route agent refund proposals to people by effect; test model confidence before it may matter.
Author: Sandeep Belgavi.

Synthetic history: 600 refund proposals from a help-desk agent at Belgavi's Book Store, each
with an amount, whether the effect is reversible (store credit) or not (card refund), the
confidence the model reported, and whether a reviewer later judged the proposal correct.
The generator makes stated confidence overconfident on purpose, as a stand-in for a model
whose confidence has never been checked. Nothing here measures a real model.

Policies compared on the second half (the first half is used for calibration):
- effect_rules:      the existing deterministic rules decide; confidence is ignored
- confidence_gate:   confidence >= 0.9 auto-executes, whatever the effect
- confidence_adds:   effect rules, plus low confidence adds a review (never removes one)
- calibrated_relief: effect rules, but small reversible proposals in a confidence bucket whose
                     calibrated accuracy has a Wilson lower bound >= 0.97 may skip review
"""
import json, math, random

LIMIT_AUTO = 50.00      # existing rule: refunds above this always need a person
TARGET = 0.97           # accuracy a reviewer-free class must demonstrably reach


def history(n=600, seed=1104):
    rng = random.Random(seed)
    rows = []
    for i in range(n):
        amount = round(5 + rng.random() * 115, 2)
        reversible = rng.random() < 0.55
        hard = rng.random() < 0.25                      # unusual cases: damaged, partial, repeat claims
        p_correct = 0.78 if hard else 0.95
        correct = rng.random() < p_correct
        stated = min(0.99, 0.86 + rng.random() * 0.13) if (not hard or rng.random() < 0.7) else 0.6 + rng.random() * 0.25
        rows.append({'id': f'CASE-{7000 + i}', 'amount': amount, 'reversible': reversible,
                     'confidence': round(stated, 3), 'correct': correct})
    return rows


def wilson_lower(k, n, z=1.96):
    if n == 0:
        return 0.0
    p = k / n
    d = 1 + z * z / n
    return (p + z * z / (2 * n) - z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / d


def bucket(c):
    return min(9, int(c * 10)) / 10


def calibration(rows):
    table = {}
    for r in rows:
        b = table.setdefault(bucket(r['confidence']), {'n': 0, 'correct': 0, 'stated': 0.0})
        b['n'] += 1
        b['correct'] += r['correct']
        b['stated'] += r['confidence']
    out = {}
    for b, v in sorted(table.items()):
        out[f'{b:.1f}'] = {'n': v['n'], 'stated_mean': round(v['stated'] / v['n'], 3),
                           'observed': round(v['correct'] / v['n'], 3),
                           'wilson_lower': round(wilson_lower(v['correct'], v['n']), 3)}
    return out


def needs_person_by_effect(r):
    return r['amount'] > LIMIT_AUTO or not r['reversible']


def evaluate(policy, rows, calib=None):
    reviews = wrong_auto = wrong_caught = 0
    wrong_auto_amount = 0.0
    for r in rows:
        if policy == 'effect_rules':
            person = needs_person_by_effect(r)
        elif policy == 'confidence_gate':
            person = r['confidence'] < 0.9
        elif policy == 'confidence_adds':
            person = needs_person_by_effect(r) or r['confidence'] < 0.9
        elif policy == 'calibrated_relief':
            b = calib.get(f'{bucket(r["confidence"]):.1f}')
            relieved = b is not None and b['wilson_lower'] >= TARGET
            person = needs_person_by_effect(r) or not relieved
        else:
            raise ValueError(policy)
        if person:
            reviews += 1
            wrong_caught += not r['correct']
        elif not r['correct']:
            wrong_auto += 1
            wrong_auto_amount += r['amount']
    return {'reviews': reviews, 'wrong_auto_executed': wrong_auto,
            'wrong_auto_amount': round(wrong_auto_amount, 2), 'wrong_caught_by_review': wrong_caught}


def main():
    rows = history()
    calib_rows, test_rows = rows[:300], rows[300:]
    calib = calibration(calib_rows)
    result = {'calibration_on_first_300': calib,
              'test_cases': len(test_rows), 'wrong_in_test': sum(not r['correct'] for r in test_rows),
              'policies': {p: evaluate(p, test_rows, calib) for p in
                           ('effect_rules', 'confidence_gate', 'confidence_adds', 'calibrated_relief')}}
    return result


if __name__ == '__main__':
    print(json.dumps(main(), indent=1))
