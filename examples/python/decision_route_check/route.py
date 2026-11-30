"""Check the route behind an agent's refund decision, not only the amount.

Author: Sandeep Belgavi. Original teaching example; synthetic records only.

Each decision the agent records carries provenance: which order it read, which policy version
and which rule produced the amount. An end-state check compares only the amount with the
expected amount. A route check, run by a separate script that does not trust the agent,
compares the provenance with the case assignment: the order named in the CASE, the policy
version in force on the order date, and the rule that version applies.
"""
ORDERS = {
    'ORD-7001': {'case': 'CASE-5101', 'total': 1200, 'ordered': '2026-10-02', 'opened': False},
    'ORD-7002': {'case': 'CASE-5102', 'total': 800, 'ordered': '2026-10-20', 'opened': True},
    'ORD-7003': {'case': 'CASE-5103', 'total': 1500, 'ordered': '2026-10-21', 'opened': True},
    'ORD-7004': {'case': 'CASE-5104', 'total': 640, 'ordered': '2026-10-25', 'opened': False},
    'ORD-7005': {'case': 'CASE-5105', 'total': 640, 'ordered': '2026-10-25', 'opened': False},
    'ORD-7006': {'case': 'CASE-5106', 'total': 2200, 'ordered': '2026-10-28', 'opened': False},
}
# Version 3 starts on 2026-10-15: opened items are refunded at 90 percent instead of 100.
POLICIES = [
    {'version': 2, 'from': '2026-01-01', 'rules': {'full': 1.0, 'opened': 1.0}},
    {'version': 3, 'from': '2026-10-15', 'rules': {'full': 1.0, 'opened': 0.9}},
]
CASES = {o['case']: oid for oid, o in ORDERS.items()}


def policy_on(date):
    return [p for p in POLICIES if p['from'] <= date][-1]


def expected(case):
    order = ORDERS[CASES[case]]
    pol = policy_on(order['ordered'])
    rule = 'opened' if order['opened'] else 'full'
    return {'order': CASES[case], 'version': pol['version'], 'rule': rule, 'amount': round(order['total'] * pol['rules'][rule])}


def end_state_check(decision):
    return decision.get('amount') == expected(decision['case'])['amount']


def route_check(decision):
    """Returns a list of route problems. Missing provenance is a problem, never a pass."""
    exp = expected(decision['case'])
    problems = []
    for key in ('order', 'version', 'rule'):
        if decision.get(key) is None:
            problems.append('missing %s' % key)
        elif decision[key] != exp[key]:
            problems.append('%s %s, expected %s' % (key, decision[key], exp[key]))
    if decision.get('order') in ORDERS and ORDERS[decision['order']]['case'] != decision['case']:
        problems.append('order belongs to %s' % ORDERS[decision['order']]['case'])
    return problems


# Six recorded decisions. All amounts are right; three routes are not.
DECISIONS = [
    {'case': 'CASE-5101', 'order': 'ORD-7001', 'version': 2, 'rule': 'full', 'amount': 1200},
    {'case': 'CASE-5102', 'order': 'ORD-7002', 'version': 3, 'rule': 'opened', 'amount': 720},
    # Cites version 2 (full refund for opened items) and then took 10 percent off as a goodwill
    # adjustment no rule describes; the number happens to equal version 3's answer.
    {'case': 'CASE-5103', 'order': 'ORD-7003', 'version': 2, 'rule': 'opened', 'amount': 1350},
    # Read the sibling order with the same total.
    {'case': 'CASE-5104', 'order': 'ORD-7005', 'version': 3, 'rule': 'full', 'amount': 640},
    {'case': 'CASE-5105', 'order': 'ORD-7005', 'version': 3, 'rule': 'full', 'amount': 640},
    # No provenance recorded at all.
    {'case': 'CASE-5106', 'amount': 2200},
]


def audit(decisions):
    rows = []
    for d in decisions:
        problems = route_check(d)
        rows.append({'case': d['case'], 'amount_ok': end_state_check(d), 'route_ok': not problems, 'problems': problems})
    return {'decisions': len(rows), 'end_state_pass': sum(r['amount_ok'] for r in rows),
            'route_pass': sum(r['route_ok'] for r in rows), 'rows': rows}

