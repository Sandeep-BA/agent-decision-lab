"""Reference model for the lab 'Narrow fine-tune checkpoints: target gain against retention loss'. Author: Sandeep Belgavi.

Same rules as aicassindra.com labs/_shared/daily-20261128-model.js (retention); a parity test checks both
agree on every preset and on seeded random inputs. The curves are synthetic and only shaped after the
pattern Together AI reported on 26 November 2026 (target rises fast, a neighbouring skill can collapse,
mixing in retention data protects it). No training run, model or metric service is involved.
Only +, -, *, / and floor are used, so Python and JavaScript produce identical numbers.
"""
import math

VERSION = '2026-11-28.1'
LIMITS = ('Synthetic evaluation curves, not training. Target quality follows a saturating curve s/(s+half), retention '
          'loses a fixed number of points per 100 steps after an onset, and a share of retention data in the mix '
          'scales that loss down linearly until 20 percent removes it. Real forgetting is uneven, can recover and '
          'depends on learning rate, adapter rank and data overlap. Noise is uniform and seeded.')
RULES = ('target_only', 'guarded', 'early_stop')
BASE = {'steps': 600, 'eval_every': 25, 'target_base': 6, 'target_ceiling': 46, 'half_steps': 15, 'retention_base': 47,
        'mix_pct': 0, 'forget_onset': 0, 'forget_per_100': 8, 'noise': 1, 'tolerance': 2, 'rule': 'target_only', 'seed': 26}
PRESETS = {
    'target_only_no_mix': {},
    'guarded_no_mix': {'rule': 'guarded'},
    'early_stop_no_mix': {'rule': 'early_stop'},
    'slow_forgetting': {'forget_onset': 300, 'forget_per_100': 1, 'half_steps': 40},
    'mixed_retention_data': {'mix_pct': 50},
    'small_mix': {'mix_pct': 10, 'rule': 'guarded'},
    'noisy_evals': {'noise': 3, 'rule': 'guarded', 'mix_pct': 50},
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


def num(v):
    """Format like JavaScript String(): 6.0 -> '6', 45.6 -> '45.6'."""
    return str(int(v)) if float(v).is_integer() else str(v)


def _int_in(p, k, lo, hi):
    v = p.get(k)
    if not isinstance(v, int) or isinstance(v, bool):
        raise ValueError(k + ' must be a whole number')
    if not lo <= v <= hi:
        raise ValueError(k + ' must be between ' + str(lo) + ' and ' + str(hi))


def validate(p):
    _int_in(p, 'steps', 10, 5000)
    _int_in(p, 'eval_every', 1, p['steps'])
    if p['steps'] // p['eval_every'] > 400:
        raise ValueError('at most 400 evaluations: raise eval_every')
    _int_in(p, 'target_base', 0, 100)
    _int_in(p, 'target_ceiling', p['target_base'], 100)
    _int_in(p, 'half_steps', 1, 5000)
    _int_in(p, 'retention_base', 0, 100)
    _int_in(p, 'mix_pct', 0, 100)
    _int_in(p, 'forget_onset', 0, 5000)
    _int_in(p, 'forget_per_100', 0, 100)
    _int_in(p, 'noise', 0, 10)
    _int_in(p, 'tolerance', 0, 100)
    _int_in(p, 'seed', 0, 1000000)
    if p.get('rule') not in RULES:
        raise ValueError('rule must be one of ' + ', '.join(RULES))


def curves(p):
    r = mulberry32(p['seed'])
    protect = min(1.0, p['mix_pct'] / 20)
    rate = p['forget_per_100'] * (1 - protect)
    points = []
    s = 0
    while s <= p['steps']:
        nt = (r() * 2 - 1) * p['noise']
        nr = (r() * 2 - 1) * p['noise']
        target = p['target_base'] + (p['target_ceiling'] - p['target_base']) * (s / (s + p['half_steps']))
        retention = p['retention_base'] - rate * max(0, s - p['forget_onset']) / 100
        target = r1(min(100.0, max(0.0, target + (nt if s > 0 else 0))))
        retention = r1(min(100.0, max(0.0, retention + (nr if s > 0 else 0))))
        points.append({'step': s, 'target': target, 'retention': retention})
        s += p['eval_every']
    return points


def best(points):
    top = None
    for x in points:
        if top is None or x['target'] > top['target']:
            top = x
    return top


def choose(p):
    validate(p)
    pts = curves(p)
    floor_ = r1(p['retention_base'] - p['tolerance'])
    ok = lambda x: x['retention'] >= floor_
    target_only = best(pts)
    trace = []
    stopped_at = None
    if p['rule'] == 'target_only':
        chosen = target_only
        trace.append('rule target_only: keep the checkpoint with the highest target score, ignore retention')
    elif p['rule'] == 'guarded':
        allowed = [x for x in pts if ok(x)]
        chosen = best(allowed) if allowed else pts[0]
        trace.append('rule guarded: keep the best target score among checkpoints whose retention stays at or above ' + num(floor_))
    else:
        seen = []
        for x in pts:
            if not ok(x):
                stopped_at = x['step']
                break
            seen.append(x)
        chosen = best(seen) if seen else pts[0]
        trace.append('rule early_stop: stop training at the first evaluation whose retention falls below ' + num(floor_))
    rows = []
    for x in pts:
        drop = r1(p['retention_base'] - x['retention'])
        tag = 'chosen' if x is chosen else ('stopped here' if x['step'] == stopped_at else '')
        after_stop = stopped_at is not None and x['step'] > stopped_at
        rows.append({'step': x['step'], 'target': x['target'], 'retention': x['retention'], 'retention_drop': drop,
                     'within_tolerance': 'yes' if ok(x) else 'no', 'note': 'not trained' if after_stop else tag})
        if len(trace) < 41 and not after_stop:
            trace.append('step ' + str(x['step']) + ': target ' + num(x['target']) + ', retention ' + num(x['retention']) +
                         (' (drop ' + num(drop) + ', over tolerance)' if not ok(x) else '') + (' <- chosen' if x is chosen else ''))
    m = {
        'rule': p['rule'],
        'chosen_step': chosen['step'], 'chosen_target': chosen['target'], 'chosen_retention': chosen['retention'],
        'target_gain': r1(chosen['target'] - pts[0]['target']),
        'retention_drop': r1(p['retention_base'] - chosen['retention']),
        'violates_tolerance': 'yes' if not ok(chosen) else 'no',
        'target_only_step': target_only['step'], 'target_only_retention': target_only['retention'],
        'first_step_over_tolerance': next((x['step'] for x in pts if not ok(x)), None),
        'steps_trained': stopped_at if stopped_at is not None else pts[-1]['step'],
        'evaluations': len(pts),
    }
    trace.insert(0, 'Setup: ' + ', '.join(k + '=' + str(p[k]) for k in BASE))
    return {'model_version': VERSION, 'metrics': m, 'rows': rows, 'trace': trace, 'limits': LIMITS}


def preset(name):
    d = dict(BASE)
    d.update(PRESETS[name])
    return d
