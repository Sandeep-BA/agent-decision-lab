"""Close a performance-regression task when the metric recovers, not when the fix merges. Author: Sandeep Belgavi.

Reference model for the lab 'Regression task closure: merged fix versus measured recovery'; same rules
as aicassindra.com labs/_shared/daily-20261120-model.js (recovery), checked by a parity test.

Each synthetic task is a latency regression (percent slower than baseline) on a search service at
Belgavi's Book Store. Its fix recovers some share of the regression: most fixes recover nearly all,
some only part, some nothing. Policy 'close_on_merge' resolves the task when the fix merges.
Policy 'measured' waits for deploy plus an observation window, compares the metric with the
baseline before the regression, then:
  measured recovery >= full threshold     -> resolved
  >= partial threshold                    -> original resolved, a follow-up task opened for the rest
  below                                   -> back to needs investigation
  baseline expired before measurement     -> cannot verify, kept open
"""
import math

VERSION = '2026-11-20.1'
POLICIES = ('close_on_merge', 'measured')
TRACE = 60
LIMITS = ('Synthetic regressions, fixes and measurements. Recovery is one number per task with uniform noise; '
          'real metrics are noisy distributions, seasonal and shared between overlapping changes. The model '
          'never lets a fix make things worse by more than 10 percent of the regression, and it has no '
          'agent: it only applies the closure rule.')
BASE = {'tasks': 40, 'full_pct': 55, 'partial_pct': 25, 'deploy_delay_h': 12, 'window_h': 24, 'noise_pts': 4,
        'retention_h': 168, 'full_threshold': 90, 'partial_threshold': 30, 'policy': 'measured', 'seed': 29}
PRESETS = {
    'close_on_merge': {'policy': 'close_on_merge'},
    'measured': {},
    'measured_short_window': {'window_h': 2},
    'measured_short_retention': {'retention_h': 96},
    'measured_slow_deploys': {'deploy_delay_h': 72},
    'mostly_partial_fixes': {'full_pct': 20, 'partial_pct': 60},
    'mostly_partial_close_on_merge': {'full_pct': 20, 'partial_pct': 60, 'policy': 'close_on_merge'},
}


def rng(seed):
    a = seed & 0xFFFFFFFF

    def nxt():
        nonlocal a
        a = (a + 0x6D2B79F5) & 0xFFFFFFFF
        t = ((a ^ (a >> 15)) * (1 | a)) & 0xFFFFFFFF
        t = (((t + (((t ^ (t >> 7)) * (61 | t)) & 0xFFFFFFFF)) & 0xFFFFFFFF) ^ t) & 0xFFFFFFFF
        return ((t ^ (t >> 14)) & 0xFFFFFFFF) / 4294967296
    return nxt


def r1(x):
    return math.floor(x * 10 + 0.5) / 10


def validate(p):
    def intin(k, lo, hi):
        if not isinstance(p.get(k), int) or isinstance(p.get(k), bool):
            raise ValueError(k + ' must be a whole number')
        if not lo <= p[k] <= hi:
            raise ValueError(f'{k} must be between {lo} and {hi}')
    intin('tasks', 1, 500); intin('full_pct', 0, 100); intin('partial_pct', 0, 100 - p['full_pct'])
    intin('deploy_delay_h', 0, 720); intin('window_h', 1, 720); intin('noise_pts', 0, 50); intin('retention_h', 1, 8760)
    intin('full_threshold', 1, 100); intin('partial_threshold', 0, p['full_threshold']); intin('seed', 0, 1000000)
    if p.get('policy') not in POLICIES:
        raise ValueError('policy must be close_on_merge or measured')


def category(recovery, p):
    return 'full' if recovery >= p['full_threshold'] else 'partial' if recovery >= p['partial_threshold'] else 'none'


def run(p):
    validate(p)
    r = rng(p['seed'])
    rows, trace = [], []
    for i in range(p['tasks']):
        reg = 5 + int(r() * 26)
        u = r() * 100
        fix = 'full' if u < p['full_pct'] else 'partial' if u < p['full_pct'] + p['partial_pct'] else 'none'
        v = r()
        true = 90 + int(v * 11) if fix == 'full' else 30 + int(v * 60) if fix == 'partial' else -10 + int(v * 21)
        onset = i * 6
        merge = onset + 24 + int(r() * 72)
        deploy = merge + int(p['deploy_delay_h'] * (0.5 + r()))
        measure = deploy + p['window_h']
        noise = (r() * 2 - 1) * p['noise_pts'] * math.sqrt(24 / p['window_h'])  # shorter windows are noisier
        measured = r1(true + noise)
        task = 'PERF-' + str(i + 1).zfill(3)
        if p['policy'] == 'close_on_merge':
            outcome, closed = 'resolved at merge', merge
        elif measure - onset > p['retention_h']:
            outcome, closed = 'cannot verify: baseline expired, kept open', None
        else:
            c = category(measured, p)
            outcome = {'full': 'resolved', 'partial': 'resolved, follow-up opened',
                       'none': 'back to needs investigation'}[c]
            closed = measure if c != 'none' else None
        resolved_only = outcome in ('resolved at merge', 'resolved')
        rows.append({'task': task, 'regression_pct': reg, 'fix': fix, 'true_recovery_pct': true,
                     'measured_recovery_pct': measured if p['policy'] == 'measured' else None,
                     'onset_h': onset, 'merge_h': merge, 'measure_h': measure, 'closed_h': closed, 'outcome': outcome,
                     'closed_while_regressed': resolved_only and true < p['full_threshold']})
        if len(trace) < TRACE:
            seen = (f'measured {measured:.1f}% at hour {measure}' if p['policy'] == 'measured' else 'not measured')
            trace.append(f'{task}: {reg}% slower from hour {onset}; fix merged at hour {merge} recovers {true}% ({fix}); '
                         f'{seen}; {outcome}' + (' -- still regressed' if rows[-1]['closed_while_regressed'] else ''))
    bad = [x for x in rows if x['closed_while_regressed']]
    closed = [x for x in rows if x['closed_h'] is not None]
    misjudged = 0
    if p['policy'] == 'measured':
        misjudged = sum(1 for x in rows if not x['outcome'].startswith('cannot')
                        and category(x['measured_recovery_pct'], p) != category(x['true_recovery_pct'], p))
    metrics = {
        'policy': p['policy'], 'tasks': len(rows),
        'resolved': sum(x['outcome'] in ('resolved at merge', 'resolved') for x in rows),
        'closed_while_regressed': len(bad),
        'hidden_regression_pct_points': r1(sum(x['regression_pct'] * (100 - x['true_recovery_pct']) / 100 for x in bad)),
        'follow_ups_opened': sum(x['outcome'] == 'resolved, follow-up opened' for x in rows),
        'back_to_investigation': sum(x['outcome'] == 'back to needs investigation' for x in rows),
        'cannot_verify': sum(x['outcome'].startswith('cannot') for x in rows),
        'misjudged_by_measurement': misjudged,
        'mean_hours_onset_to_close': r1(sum(x['closed_h'] - x['onset_h'] for x in closed) / len(closed)) if closed else None,
    }
    return {'model_version': VERSION, 'metrics': metrics, 'rows': rows, 'trace': trace, 'limits': LIMITS}


def run_preset(name):
    return run(dict(BASE, **PRESETS[name]))
