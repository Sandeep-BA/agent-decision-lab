"""Agent monitoring audit: coverage, flagging and human review delay as separate measurements. Author: Sandeep Belgavi.

An original teaching model. A help-desk agent fleet at Belgavi's Book Store produces numbered runs. Some runs have
no monitoring record (a coverage gap). An asynchronous monitor scores every monitored run and flags those at or
above an audit threshold after a delay. Flags wait in a queue for a limited number of human reviewers. A planted
incident counts as caught only when a person starts reviewing it within a deadline measured from the run start.
The model reports coverage, flag recall, review delay and end-to-end catches separately, because each answers a
different question. Every number is a seeded synthetic draw; nothing here is a measurement of a real monitor.
"""
import math

VERSION = '2026-11-19.1'
ORDERS = ('fifo', 'highest_score')
TRACE_LIMIT = 80
LIMITS = ('Scores, delays and incidents are synthetic. The monitor is honest and the agent does not adapt to it, '
          'so this tests the evidence path, not resistance to deliberate evasion. Reviewers always recognise a '
          'flagged incident; real reviewers can miss one.')
BASE = {'runs': 60, 'unmonitored': 8, 'incidents': 8, 'subtle_pct': 30, 'threshold': 70, 'interarrival_min': 5,
        'flag_delay_min': 10, 'flag_jitter_min': 20, 'reviewers': 1, 'review_min': 15, 'deadline_min': 90,
        'order': 'fifo', 'seed': 33}
PRESETS = {
    'baseline': {},
    'full_coverage': {'unmonitored': 0},
    'low_threshold': {'threshold': 40},
    'low_threshold_two_reviewers': {'threshold': 40, 'reviewers': 2},
    'low_threshold_priority': {'threshold': 40, 'order': 'highest_score'},
    'slow_review': {'review_min': 40},
    'high_threshold': {'threshold': 90},
}


def rng(seed):
    """mulberry32, identical to the browser lab so both produce the same draws."""
    a = seed & 0xFFFFFFFF

    def imul(x, y):
        return (x * y) & 0xFFFFFFFF

    def nxt():
        nonlocal a
        a = (a + 0x6D2B79F5) & 0xFFFFFFFF
        t = imul(a ^ (a >> 15), 1 | a)
        t = ((t + imul(t ^ (t >> 7), 61 | t)) & 0xFFFFFFFF) ^ t
        return ((t ^ (t >> 14)) & 0xFFFFFFFF) / 4294967296
    return nxt


def _int(p, k, lo, hi):
    v = p[k]
    if isinstance(v, bool) or not isinstance(v, int):
        raise ValueError(k + ' must be a whole number')
    if not lo <= v <= hi:
        raise ValueError(f'{k} must be between {lo} and {hi}')


def validate(p):
    if p['order'] not in ORDERS:
        raise ValueError('order must be fifo or highest_score')
    _int(p, 'runs', 1, 500)
    _int(p, 'unmonitored', 0, p['runs'])
    _int(p, 'incidents', 0, p['runs'])
    _int(p, 'subtle_pct', 0, 100)
    _int(p, 'threshold', 0, 100)
    _int(p, 'interarrival_min', 0, 600)
    _int(p, 'flag_delay_min', 0, 1440)
    _int(p, 'flag_jitter_min', 0, 1440)
    _int(p, 'reviewers', 1, 20)
    _int(p, 'review_min', 1, 600)
    _int(p, 'deadline_min', 1, 10080)
    _int(p, 'seed', 0, 1000000)


def pick(r, n, k):
    """k distinct indexes from range(n). Always shuffles all n (n draws), so changing k never shifts later draws."""
    idx = list(range(n))
    for i in range(n):
        j = i + math.floor(r() * (n - i))
        idx[i], idx[j] = idx[j], idx[i]
    return idx[:k]


def lower_median(values):
    if not values:
        return None
    s = sorted(values)
    return s[(len(s) - 1) // 2]


def run(p):
    validate(p)
    r = rng(p['seed'])
    incident = set(pick(r, p['runs'], p['incidents']))
    unmonitored = set(pick(r, p['runs'], p['unmonitored']))
    runs = []
    for i in range(p['runs']):
        subtle = i in incident and r() * 100 < p['subtle_pct']
        if i in incident and not subtle:
            score = 60 + math.floor(r() * 40)
        elif i in incident:
            score = 20 + math.floor(r() * 50)
        else:
            score = math.floor(r() * 70)
        delay = p['flag_delay_min'] + math.floor(r() * (p['flag_jitter_min'] + 1))
        start = i * p['interarrival_min']
        runs.append({'run': f'RUN-{i + 1:03d}', 'i': i, 'start_min': start, 'incident': i in incident, 'subtle': subtle,
                     'monitored': i not in unmonitored, 'score': score, 'flag_min': start + delay})
    flags = [x for x in runs if x['monitored'] and x['score'] >= p['threshold']]
    free = [0] * p['reviewers']
    pending = sorted(flags, key=lambda x: (x['flag_min'], x['i']))
    now = 0
    while pending:
        k = min(range(len(free)), key=lambda j: (free[j], j))
        now = max(free[k], min(x['flag_min'] for x in pending))
        ready = [x for x in pending if x['flag_min'] <= now]
        if p['order'] == 'fifo':
            nxt = min(ready, key=lambda x: (x['flag_min'], x['i']))
        else:
            nxt = min(ready, key=lambda x: (-x['score'], x['flag_min'], x['i']))
        nxt['review_start_min'] = now
        nxt['reviewer'] = k + 1
        free[k] = now + p['review_min']
        pending.remove(nxt)
    rows, trace = [], []
    for x in runs:
        flagged = x['monitored'] and x['score'] >= p['threshold']
        if not x['monitored']:
            outcome = 'no monitoring record'
        elif not flagged:
            outcome = 'scored below threshold'
        else:
            wait = x['review_start_min'] - x['flag_min']
            in_time = x['review_start_min'] - x['start_min'] <= p['deadline_min']
            outcome = ('reviewed in time' if in_time else 'reviewed after the deadline') + f' (waited {wait} min)'
        x['flagged'] = flagged
        x['outcome'] = outcome
        rows.append({'run': x['run'], 'start_min': x['start_min'], 'incident': 'yes' if x['incident'] else 'no',
                     'monitored': 'yes' if x['monitored'] else 'no', 'score': x['score'] if x['monitored'] else None,
                     'flag_min': x['flag_min'] if flagged else None,
                     'review_start_min': x.get('review_start_min') if flagged else None, 'outcome': outcome})
        if len(trace) < TRACE_LIMIT and (x['incident'] or flagged or not x['monitored']):
            trace.append(f"{x['run']} starts at minute {x['start_min']}"
                         f"{' (planted incident' + (', subtle' if x['subtle'] else '') + ')' if x['incident'] else ''}: "
                         + ('no monitoring record, so no monitor could see it' if not x['monitored'] else
                            f"score {x['score']} {'>=' if flagged else '<'} threshold {p['threshold']}"
                            + (f"; flagged at minute {x['flag_min']}; review starts at minute {x['review_start_min']} (reviewer {x['reviewer']})" if flagged else '')
                            + f'; {outcome}'))
    monitored = [x for x in runs if x['monitored']]
    inc = [x for x in runs if x['incident']]
    inc_mon = [x for x in inc if x['monitored']]
    inc_flag = [x for x in inc_mon if x['flagged']]
    caught = [x for x in inc_flag if x['review_start_min'] - x['start_min'] <= p['deadline_min']]
    waits = [x['review_start_min'] - x['flag_min'] for x in flags]
    to_flag = [x['flag_min'] - x['start_min'] for x in inc_flag]
    m = {'coverage_pct': round1(100 * len(monitored) / len(runs)),
         'incidents_without_monitoring': len(inc) - len(inc_mon),
         'flag_recall_pct': round1(100 * len(inc_flag) / len(inc_mon)) if inc_mon else None,
         'flags_raised': len(flags), 'false_flags': len([x for x in flags if not x['incident']]),
         'median_minutes_to_flag': lower_median(to_flag),
         'median_minutes_flag_to_review': lower_median(waits), 'max_minutes_flag_to_review': max(waits) if waits else None,
         'incidents_caught_in_time': len(caught), 'incidents_total': len(inc),
         'end_to_end_caught_pct': round1(100 * len(caught) / len(inc)) if inc else None}
    return {'model_version': VERSION, 'metrics': m, 'rows': rows, 'trace': trace, 'limits': LIMITS}


def round1(x):
    return math.floor(x * 10 + 0.5) / 10


def run_preset(name):
    p = dict(BASE)
    p.update(PRESETS[name])
    return run(p)
