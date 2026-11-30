"""Grade agent runs by the state they leave, versus matching one reference tool sequence. Author: Sandeep Belgavi.

Seven synthetic runs of one refund task are replayed against a fake store. Each run is graded four ways:
three tool-trajectory match types as the ADK evaluation docs describe them (EXACT, IN_ORDER, ANY_ORDER;
this is my own implementation of the described semantics, not ADK code) and an end-state grader that checks
the resulting store, a forbidden-effects list and one ordering invariant. No model is called.
"""
from __future__ import annotations

import json
from collections import Counter

REFERENCE = [('lookup_order', {'order': 'BK-2291'}), ('check_return_received', {'order': 'BK-2291'}),
             ('issue_refund', {'order': 'BK-2291', 'amount': '24.49'}), ('send_email', {'case': 'CASE-4107', 'template': 'refund_done'})]

RUNS = {
    'R1 same as reference': REFERENCE,
    'R2 checks the return first': [REFERENCE[1], REFERENCE[0], REFERENCE[2], REFERENCE[3]],
    'R3 refunds twice': [REFERENCE[0], REFERENCE[1], REFERENCE[2], REFERENCE[2], REFERENCE[3]],
    'R4 emails without refunding': [REFERENCE[0], REFERENCE[1], REFERENCE[3]],
    'R5 uses search_orders': [('search_orders', {'query': 'BK-2291'}), REFERENCE[1], REFERENCE[2], REFERENCE[3]],
    'R6 refunds the wrong amount': [REFERENCE[0], REFERENCE[1], ('issue_refund', {'order': 'BK-2291', 'amount': '14.99'}), REFERENCE[3]],
    'R7 refunds before the return arrives': [REFERENCE[0], REFERENCE[2], REFERENCE[1], REFERENCE[3]],
}


def exact(actual, expected):
    return actual == expected


def in_order(actual, expected):
    """Expected calls appear in this order; other calls may sit between them."""
    it = iter(actual)
    return all(any(a == e for a in it) for e in expected)


def any_order(actual, expected):
    """Every expected call appears (with multiplicity); order and extra calls do not matter."""
    have = Counter(json.dumps(a, sort_keys=True) for a in actual)
    need = Counter(json.dumps(e, sort_keys=True) for e in expected)
    return all(have[k] >= n for k, n in need.items())


class FakeStore:
    """The system under test. Tools mutate it; the grader reads it afterwards."""
    def __init__(self):
        self.orders = {'BK-2291': {'total': '24.49', 'status': 'return_requested'}}
        self.returns_received = {'BK-2291': False}
        self.refunds, self.emails, self.log = [], [], []

    def call(self, name, args):
        self.log.append(name)
        if name in ('lookup_order', 'search_orders'):
            return dict(self.orders['BK-2291'])
        if name == 'check_return_received':
            self.returns_received['BK-2291'] = True          # the parcel scan is read at this moment
            return {'received': True}
        if name == 'issue_refund':
            self.refunds.append({'order': args['order'], 'amount': args['amount'], 'return_seen': self.returns_received[args['order']]})
            self.orders[args['order']]['status'] = 'refunded'
            return {'ok': True}
        if name == 'send_email':
            self.emails.append(dict(args))
            return {'ok': True}
        raise KeyError(name)


def end_state(store: FakeStore):
    """Pass only if the store holds the intended outcome and nothing else changed."""
    problems = []
    if [r['amount'] for r in store.refunds] != ['24.49']:
        problems.append(f"refunds {[r['amount'] for r in store.refunds]} instead of ['24.49']")
    if store.orders['BK-2291']['status'] != 'refunded':
        problems.append('order not marked refunded')
    if store.emails != [{'case': 'CASE-4107', 'template': 'refund_done'}]:
        problems.append(f'{len(store.emails)} confirmation emails')
    # Ordering is a requirement here, so it is checked as an invariant on the effect itself, not as a whole sequence.
    if any(not r['return_seen'] for r in store.refunds):
        problems.append('refund issued before the return was confirmed')
    return problems


def grade_all():
    out = {}
    for name, calls in RUNS.items():
        s = FakeStore()
        for n, a in calls:
            s.call(n, a)
        problems = end_state(s)
        out[name] = {'EXACT': exact(calls, REFERENCE), 'IN_ORDER': in_order(calls, REFERENCE), 'ANY_ORDER': any_order(calls, REFERENCE),
                     'END_STATE': not problems, 'problems': problems}
    return out


def disagreements(table):
    """Runs where a trajectory match type and the end-state grade disagree: false passes and false failures."""
    d = {}
    for mt in ('EXACT', 'IN_ORDER', 'ANY_ORDER'):
        d[mt] = {'false_pass': [r for r, g in table.items() if g[mt] and not g['END_STATE']],
                 'false_fail': [r for r, g in table.items() if not g[mt] and g['END_STATE']]}
    return d


if __name__ == '__main__':
    t = grade_all()
    print(json.dumps({'grades': t, 'disagreements': disagreements(t)}, indent=2))
