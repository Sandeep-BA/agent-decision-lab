"""N-version agreement gate for irreversible agent actions. Author: Sandeep Belgavi.

Two checkers decide approve or refuse; a deterministic comparator executes only on agreement and re-applies
hard limits. The arithmetic shows how error correlation between checkers changes silent errors and
escalations. Synthetic data only; no model is called.
"""
import argparse, json, random


def rates(p1, p2, r):
    """Silent (both wrong) and escalated (disagree) rates for two binary checkers with error correlation r."""
    if not (0 <= p1 <= 1 and 0 <= p2 <= 1 and -1 <= r <= 1):
        raise ValueError('rates out of range')
    both = p1 * p2 + r * ((p1 * (1 - p1)) * (p2 * (1 - p2))) ** 0.5
    if not max(0.0, p1 + p2 - 1) - 1e-12 <= both <= min(p1, p2) + 1e-12:
        raise ValueError('correlation not achievable for these error rates')
    return {'silent': both, 'escalated': p1 + p2 - 2 * both}


def simulate(p, r, n=200000, seed=7):
    """Seeded simulation: a shared hard-case draw with probability r, otherwise independent errors."""
    rng = random.Random(seed)
    both = dis = 0
    for _ in range(n):
        if rng.random() < r:
            e1 = e2 = rng.random() < p
        else:
            e1, e2 = rng.random() < p, rng.random() < p
        both += e1 and e2
        dis += e1 != e2
    return {'silent': both / n, 'escalated': dis / n}


def measure(first_wrong, second_wrong, both_wrong, total):
    """Estimate the error correlation of a checker pair from a labelled replay."""
    p1, p2, b = first_wrong / total, second_wrong / total, both_wrong / total
    denom = ((p1 * (1 - p1)) * (p2 * (1 - p2))) ** 0.5
    corr = (b - p1 * p2) / denom if denom else 0.0
    return {'p1': p1, 'p2': p2, 'both': b, 'correlation': round(corr, 4), 'disagree': p1 + p2 - 2 * b}


def gate(decisions, required=('approve', 'amount', 'reason_code')):
    first = decisions[0]
    for d in decisions[1:]:
        for field in required:
            if d.get(field) != first.get(field):
                return {'action': 'escalate', 'field': field, 'values': [x.get(field) for x in decisions]}
    if first['approve'] and first['amount'] > first['order_total']:
        return {'action': 'refuse', 'field': 'amount', 'values': [first['amount'], first['order_total']]}
    return {'action': 'execute' if first['approve'] else 'refuse'}


CASES = {
    'CASE-5203': [dict(approve=True, amount=142.50, reason_code='damaged_in_transit', order_total=142.50),
                  dict(approve=True, amount=142.50, reason_code='damaged_in_transit', order_total=142.50)],
    'CASE-5211': [dict(approve=False, amount=0.0, reason_code='not_received', order_total=96.00),
                  dict(approve=True, amount=96.00, reason_code='damaged_in_transit', order_total=96.00)],
    'CASE-5214': [dict(approve=True, amount=18.00, reason_code='wrong_item', order_total=180.00),
                  dict(approve=True, amount=180.00, reason_code='wrong_item', order_total=180.00)],
    'CASE-5220': [dict(approve=True, amount=260.00, reason_code='damaged_in_transit', order_total=210.00),
                  dict(approve=True, amount=260.00, reason_code='damaged_in_transit', order_total=210.00)],
}


def table(p=0.05):
    rows = []
    for r in (0.0, 0.3, 0.6, 1.0):
        a = rates(p, p, r)
        rows.append({'correlation': r, 'silent_pct': round(a['silent'] * 100 + 1e-9, 2), 'escalated_pct': round(a['escalated'] * 100 + 1e-9, 2),
                     'fewer_silent_than_one': round(p / a['silent'], 1)})
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args()
    out = {'table': table(), 'cases': {k: gate(v) for k, v in CASES.items()}}
    if a.json:
        print(json.dumps(out, indent=1))
        return
    for row in out['table']:
        print(f"r={row['correlation']:.1f} silent={row['silent_pct']:.2f}% escalated={row['escalated_pct']:.2f}% fewer_silent={row['fewer_silent_than_one']}x")
    for k, v in out['cases'].items():
        print(k, v)


if __name__ == '__main__':
    main()
