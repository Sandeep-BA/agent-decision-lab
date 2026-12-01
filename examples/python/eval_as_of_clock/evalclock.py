"""Eval cases whose expected answer depends on today's date. Author: Sandeep Belgavi.

A return-eligibility tool for Belgavi's Book Store says whether a delivered order can still be returned within a
30-day window (day 30 after delivery is the last allowed day). An eval suite was written on 2026-10-20 with expected
answers computed that day. Two harnesses run the same cases:
  wall_clock - the tool reads date.today() (here: a run date passed in, standing for the machine clock)
  pinned     - every case carries an as_of date; the tool and the expectation both use it
The agent under test is a stand-in that calls the tool and repeats its answer, so any failure is the eval's fault.
"""
from datetime import date, timedelta

WINDOW_DAYS = 30
AUTHORED = date(2026, 10, 20)


def eligible(delivered, today):
    """The deterministic rule the agent's tool implements."""
    return (today - delivered).days <= WINDOW_DAYS


# Cases as written on AUTHORED. 'expected' was computed on that day and frozen as a literal.
CASES = [
    {'id': 'CASE-6101', 'order': 'BB-1601', 'delivered': date(2026, 10, 18), 'expected': True},
    {'id': 'CASE-6102', 'order': 'BB-1602', 'delivered': date(2026, 10, 1), 'expected': True},
    {'id': 'CASE-6103', 'order': 'BB-1603', 'delivered': date(2026, 9, 20), 'expected': True},   # day 30 on AUTHORED
    {'id': 'CASE-6104', 'order': 'BB-1604', 'delivered': date(2026, 9, 19), 'expected': False},  # day 31
    {'id': 'CASE-6105', 'order': 'BB-1605', 'delivered': date(2026, 8, 2), 'expected': False},
    {'id': 'CASE-6106', 'order': 'BB-1606', 'delivered': date(2026, 10, 15), 'expected': True},
]


def agent_answer(case, tool_today):
    """Stand-in agent: calls the tool and reports its answer."""
    return eligible(case['delivered'], tool_today)


def run_wall_clock(run_date):
    rows = []
    for c in CASES:
        got = agent_answer(c, run_date)
        rows.append({'case': c['id'], 'expected': c['expected'], 'got': got, 'passed': got == c['expected']})
    return rows


def pinned_cases():
    """The same cases rewritten: as_of fixed, delivery stored as days before as_of, and the reviewed literal answer kept.
    The expectation is never recomputed from the tool's rule, or a bug in the rule would grade itself."""
    out = []
    for c in CASES:
        age = (AUTHORED - c['delivered']).days
        out.append({'id': c['id'], 'order': c['order'], 'as_of': AUTHORED, 'delivered_days_before': age,
                    'expected': c['expected']})
    return out


def run_pinned(run_date, cases=None):
    """run_date is ignored on purpose: the tool receives each case's as_of."""
    rows = []
    for c in cases or pinned_cases():
        delivered = c['as_of'] - timedelta(days=c['delivered_days_before'])
        got = agent_answer({'delivered': delivered}, c['as_of'])
        rows.append({'case': c['id'], 'expected': c['expected'], 'got': got, 'passed': got == c['expected']})
    return rows


def boundary_variants(case):
    """Three runs per date-dependent case around the window edge: the day before the last allowed day, the last allowed day and the first refused day."""
    out = []
    # Expected answers come from the written policy text (day 30 is the last allowed day), reviewed by a person.
    for age, label, allowed in ((WINDOW_DAYS - 1, 'day 29', True), (WINDOW_DAYS, 'day 30', True), (WINDOW_DAYS + 1, 'day 31', False)):
        out.append({'id': f"{case['id']}/{label}", 'as_of': AUTHORED, 'delivered_days_before': age, 'expected': allowed})
    return out


def stale_expectations(run_date):
    """Cases whose frozen literal no longer matches the rule evaluated at run_date: the expectation changed meaning."""
    return [c['id'] for c in CASES if eligible(c['delivered'], run_date) != c['expected']]


def report():
    out = {'authored': AUTHORED.isoformat(), 'runs': {}}
    for d in (AUTHORED, date(2026, 10, 31), date(2026, 11, 18), date(2027, 1, 5)):
        wall = run_wall_clock(d)
        pinned = run_pinned(d)
        out['runs'][d.isoformat()] = {
            'wall_clock_failures': [r['case'] for r in wall if not r['passed']],
            'pinned_failures': [r['case'] for r in run_pinned(d) if not r['passed']],
            'stale_expectations': stale_expectations(d),
            'pinned_passes': sum(r['passed'] for r in pinned)}
    edge = [v for c in CASES[:1] for v in boundary_variants(c)]
    out['boundary_runs'] = [{'id': r['case'], 'expected': r['expected'], 'got': r['got'], 'passed': r['passed']}
                            for r in run_pinned(None, edge)]
    # A tool bug that only shows at the edge: an off-by-one implementation (< instead of <=).
    global eligible
    good = eligible
    eligible = lambda delivered, today: (today - delivered).days < WINDOW_DAYS  # noqa: E731
    try:
        out['off_by_one_caught_by'] = {
            'original_cases_on_authored_date': [r['case'] for r in run_pinned(None) if not r['passed']],
            'boundary_runs': [r['case'] for r in run_pinned(None, edge) if not r['passed']]}
    finally:
        eligible = good
    return out
