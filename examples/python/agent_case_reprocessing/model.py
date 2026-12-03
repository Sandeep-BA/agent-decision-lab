"""Reference model for the lab 'Reprocessing past agent cases: changed decisions and repeated effects'. Author: Sandeep Belgavi.

Same rules as aicassindra.com labs/_shared/daily-20261128-model.js (reprocess); a parity test checks both
agree on every preset and on seeded random inputs. Everything is synthetic: there is no model, no agent
and no side-effecting service. A deterministic stand-in plays the old and the new agent version.
"""
import math

VERSION = '2026-11-28.1'
TRACE = 40
LIMITS = ('Synthetic cases. Version 1 and version 2 of the agent are deterministic stand-ins driven by error, fix and '
          'regression rates, not models. Input drift is modelled as the live record saying the case was already '
          'resolved, which makes an unpinned rerun decline. Real reprocessing also meets rate limits, partial failures '
          'and effects that cannot be compensated; this model does not.')
ACTIONS = ['refund', 'replace', 'deny', 'update_address']
CATEGORY = {'refund': 'refund request', 'replace': 'damaged copy', 'deny': 'out-of-policy return', 'update_address': 'address change'}
EFFECT = {'refund': 'refund issued', 'replace': 'replacement shipped', 'deny': 'decline email sent', 'update_address': 'address updated'}
POLICIES = ('report_only', 'keyed_effects', 'naive_replay')
BASE = {'cases': 200, 'v1_error_pct': 12, 'fix_pct': 80, 'regress_pct': 3, 'drift_pct': 10, 'pinned': 'yes', 'policy': 'report_only', 'seed': 28}
PRESETS = {
    'report_first': {},
    'unpinned_inputs': {'pinned': 'no'},
    'naive_replay': {'policy': 'naive_replay'},
    'keyed_effects': {'policy': 'keyed_effects'},
    'keyed_effects_unpinned': {'policy': 'keyed_effects', 'pinned': 'no'},
    'risky_fix': {'regress_pct': 15},
    'small_backlog': {'cases': 40, 'seed': 7},
}


def mulberry32(seed):
    state = seed & 0xFFFFFFFF

    def nxt():
        nonlocal state
        state = (state + 0x6D2B79F5) & 0xFFFFFFFF
        t = state
        t = ((t ^ (t >> 15)) * (t | 1)) & 0xFFFFFFFF
        t ^= (t + (((t ^ (t >> 7)) * (t | 61)) & 0xFFFFFFFF)) & 0xFFFFFFFF
        return ((t ^ (t >> 14)) & 0xFFFFFFFF) / 4294967296
    return nxt


def r1(x):
    return math.floor(x * 10 + 0.5) / 10


def _int_in(p, k, lo, hi):
    v = p.get(k)
    if not isinstance(v, int) or isinstance(v, bool):
        raise ValueError(k + ' must be a whole number')
    if not lo <= v <= hi:
        raise ValueError(k + ' must be between ' + str(lo) + ' and ' + str(hi))


def validate(p):
    _int_in(p, 'cases', 1, 2000)
    for k in ('v1_error_pct', 'fix_pct', 'regress_pct', 'drift_pct'):
        _int_in(p, k, 0, 100)
    _int_in(p, 'seed', 0, 1000000)
    if p.get('pinned') not in ('yes', 'no'):
        raise ValueError('pinned must be yes or no')
    if p.get('policy') not in POLICIES:
        raise ValueError('policy must be one of ' + ', '.join(POLICIES))


def wrong_choice(u, truth):
    others = [a for a in ACTIONS if a != truth]
    return others[math.floor(u * 3)]


def reprocess(p):
    validate(p)
    r = mulberry32(p['seed'])
    rows, trace = [], []
    m = {k: 0 for k in ('changed', 'fixes', 'regressions', 'still_wrong_changed', 'drift_diffs', 'v1_correct', 'v2_correct',
                        'effects_executed', 'repeated_effects', 'conflicting_effects', 'compensations_queued',
                        'wrong_effects_applied', 'review_queue')}
    for i in range(p['cases']):
        u = [r() for _ in range(7)]
        case = 'CASE-' + str(4001 + i)
        truth = ACTIONS[math.floor(u[0] * 4)]
        v1 = truth if u[1] * 100 >= p['v1_error_pct'] else wrong_choice(u[2], truth)
        if v1 != truth:
            v2_pinned = truth if u[3] * 100 < p['fix_pct'] else v1
        else:
            v2_pinned = wrong_choice(u[5], truth) if u[4] * 100 < p['regress_pct'] else truth
        drifted = u[6] * 100 < p['drift_pct']
        v2 = 'deny' if (p['pinned'] == 'no' and drifted) else v2_pinned
        changed = v2 != v1
        if not changed:
            kind = 'unchanged'
        elif v2 != v2_pinned:
            kind = 'input drift'
        elif v2 == truth:
            kind = 'fix'
        elif v1 == truth:
            kind = 'regression'
        else:
            kind = 'still wrong'
        m['v1_correct'] += v1 == truth
        m['v2_correct'] += v2 == truth
        if changed:
            m['changed'] += 1
            m[{'input drift': 'drift_diffs', 'fix': 'fixes', 'regression': 'regressions', 'still wrong': 'still_wrong_changed'}[kind]] += 1
        policy = p['policy']
        if policy == 'report_only':
            action = 'listed for review' if changed else 'no action'
            m['review_queue'] += changed
        elif policy == 'naive_replay':
            m['effects_executed'] += 1
            if changed:
                m['conflicting_effects'] += 1
                m['wrong_effects_applied'] += v2 != truth
                action = 'executed ' + EFFECT[v2] + '; ' + EFFECT[v1] + ' still stands'
            else:
                m['repeated_effects'] += 1
                action = 'executed ' + EFFECT[v2] + ' a second time'
        else:
            if changed:
                m['effects_executed'] += 1
                m['compensations_queued'] += 1
                m['wrong_effects_applied'] += v2 != truth
                action = 'executed ' + EFFECT[v2] + '; compensation of ' + EFFECT[v1] + ' queued'
            else:
                action = 'skipped: key ' + case + ':' + EFFECT[v1].split(' ')[0] + ' already used'
        rows.append({'case': case, 'category': CATEGORY[truth], 'v1': v1, 'v2': v2, 'correct': truth,
                     'drifted': 'yes' if drifted else 'no', 'kind': kind, 'action': action})
        if changed and len(trace) < TRACE:
            trace.append(case + ' (' + CATEGORY[truth] + '): version 1 chose ' + v1 + ', version 2 chooses ' + v2 +
                         '; correct is ' + truth + '; ' + kind + '; ' + action)
    n = p['cases']
    m['cases'] = n
    m['v1_accuracy_pct'] = r1(m['v1_correct'] * 100 / n)
    m['v2_accuracy_pct'] = r1(m['v2_correct'] * 100 / n)
    m['policy'] = p['policy']
    trace.insert(0, 'Setup: ' + ', '.join(k + '=' + str(p[k]) for k in BASE))
    return {'model_version': VERSION, 'metrics': m, 'rows': rows, 'trace': trace, 'limits': LIMITS}


def preset(name):
    d = dict(BASE)
    d.update(PRESETS[name])
    return d
