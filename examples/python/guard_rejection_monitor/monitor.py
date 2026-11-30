"""Per-rule p-charts over the rejections that deterministic guards already record. Author: Sandeep Belgavi.

Each guard decision is (day, model_version, rule, rejected). For every rule a baseline period gives
the centre line p-bar; each later day gets 3-sigma limits p-bar +/- 3*sqrt(p-bar*(1-p-bar)/n), where
n is that day's number of proposals the rule checked. A day outside its limits is a signal.
"""
from collections import defaultdict
import math, random

RULES = ('refund_over_limit', 'missing_order_id', 'return_window_closed', 'unknown_isbn')


def r4(x):
    return math.floor(x * 10000 + 0.5) / 10000


def simulate(seed=7, days=28, change_day=15, per_day=400, small_days=(), small_n=40):
    """Synthetic decisions. From change_day a new model version doubles refund_over_limit and
    lowers missing_order_id; the other rules are unchanged."""
    rng = random.Random(seed)
    before = {'refund_over_limit': 0.02, 'missing_order_id': 0.06, 'return_window_closed': 0.03, 'unknown_isbn': 0.01}
    after = dict(before, refund_over_limit=0.04, missing_order_id=0.04)
    rows = []
    for day in range(1, days + 1):
        version = 'model-b' if day >= change_day else 'model-a'
        rates = after if day >= change_day else before
        n = small_n if day in small_days else per_day
        for _ in range(n):
            for rule in RULES:
                rows.append((day, version, rule, rng.random() < rates[rule]))
    return rows


def daily_counts(decisions):
    c = defaultdict(lambda: [0, 0])  # (rule, day) -> [checked, rejected]
    for day, _, rule, rejected in decisions:
        c[(rule, day)][0] += 1
        c[(rule, day)][1] += int(rejected)
        c[('ALL', day)][0] += 1
        c[('ALL', day)][1] += int(rejected)
    return c


def p_chart(decisions, baseline_days, z=3.0):
    c = daily_counts(decisions)
    days = sorted({d for _, d in c})
    out = {}
    for rule in RULES + ('ALL',):
        n0 = sum(c[(rule, d)][0] for d in baseline_days)
        x0 = sum(c[(rule, d)][1] for d in baseline_days)
        pbar = x0 / n0
        points = []
        for d in days:
            n, x = c[(rule, d)]
            p = x / n
            s = math.sqrt(pbar * (1 - pbar) / n)
            lo, hi = max(0.0, pbar - z * s), pbar + z * s
            points.append({'day': d, 'n': n, 'rejected': x, 'p': r4(p), 'lcl': r4(lo), 'ucl': r4(hi),
                           'signal': 'high' if p > hi else ('low' if p < lo else '')})
        out[rule] = {'pbar': r4(pbar), 'points': points}
    return out


def signals(chart, from_day=1):
    return {rule: [(pt['day'], pt['signal']) for pt in v['points'] if pt['signal'] and pt['day'] >= from_day]
            for rule, v in chart.items()}


def by_version(decisions):
    c = defaultdict(lambda: [0, 0])
    for _, version, rule, rejected in decisions:
        c[(version, rule)][0] += 1
        c[(version, rule)][1] += int(rejected)
    return {f'{v}/{r}': r4(x / n) for (v, r), (n, x) in sorted(c.items())}


def days_to_detect(chart, rule, change_day):
    for pt in chart[rule]['points']:
        if pt['day'] >= change_day and pt['signal']:
            return pt['day'] - change_day + 1
    return None


def compare_versions(decisions, a, b):
    """Two-proportion z statistic per rule, version b against version a (pooled over all days)."""
    c = defaultdict(lambda: [0, 0])
    for _, version, rule, rejected in decisions:
        c[(version, rule)][0] += 1
        c[(version, rule)][1] += int(rejected)
    out = {}
    for rule in RULES:
        (n1, x1), (n2, x2) = c[(a, rule)], c[(b, rule)]
        p = (x1 + x2) / (n1 + n2)
        se = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2))
        out[rule] = {'a': r4(x1 / n1), 'b': r4(x2 / n2), 'z': r4((x2 / n2 - x1 / n1) / se)}
    return out


def false_alarm_rate(seeds=100, baseline_days=range(1, 15), days=28):
    """Share of rule-days outside the limits when nothing changes."""
    hits = total = 0
    for s in range(seeds):
        ch = p_chart(simulate(seed=s, days=days, change_day=days + 1), baseline_days)
        for rule in RULES:
            for pt in ch[rule]['points']:
                if pt['day'] > max(baseline_days):
                    total += 1
                    hits += bool(pt['signal'])
    return {'rule_days': total, 'signals': hits, 'rate': r4(hits / total)}
