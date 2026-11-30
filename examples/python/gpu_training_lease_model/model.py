"""Admission on one shared GPU while a training run holds it: refuse at once, let requests wait, or drain the training.

Author: Sandeep Belgavi. Original teaching model; synthetic requests, no GPU, no scheduler and no Berth code.

The rules follow what the Berth 0.6.0 release notes and docs/leasing.md at tag v0.6.0 (14 November 2026)
describe for `berth train` and pinned runs: a protected training holds the whole card until it exits and
competing managed requests are refused immediately; a pinned run makes them wait until their own deadline;
after a scheduler restart, requests are refused until the training re-attaches (other engines get 15 seconds).
'none' is the unprotected baseline: an inference request drains the training, which resumes from its last
checkpoint. All times are whole seconds so the browser port computes the same numbers.
The browser lab ports this file line for line; lab_expected.json pins both to the same output.
"""

M32 = 0xFFFFFFFF
MODEL_VERSION = '2026-11-15.1'
PROTECTIONS = ('train_lock', 'pinned', 'none')
RESTART_RULES = ('until_reattach', 'fixed_15s', 'no_grace')
FIXED_GRACE_S = 15
RETRY_EVERY_S = 10
TRACE_LIMIT = 40
LIMITS = ('One card, one training run, inference requests that each need the whole card for a fixed time, and clients '
          'that either give up at a deadline or move to a second card. Admission only: no VRAM accounting, no partial '
          'sharing, no queue priorities, no unmanaged processes (which a cooperative scheduler cannot stop) and no '
          'out-of-memory modelling; a collision only counts an inference admitted onto a card the training still holds.')


def rnd(x, d):
    f = 10 ** d
    return int(x * f + 0.5) / f if x >= 0 else -int(-x * f + 0.5) / f


def imul(a, b):
    return (a * b) & M32


def rng(seed):
    """mulberry32, identical to the JavaScript port."""
    state = [seed & M32]

    def nxt():
        a = (state[0] + 0x6D2B79F5) & M32
        state[0] = a
        t = imul(a ^ (a >> 15), 1 | a)
        t = ((t + imul(t ^ (t >> 7), 61 | t)) & M32) ^ t
        return ((t ^ (t >> 14)) & M32) / 4294967296
    return nxt


def randint(r, lo, hi):
    return lo + int(r() * (hi - lo + 1))


def is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def validate(p):
    bounds = {'training_minutes': (10, 600), 'checkpoint_minutes': (1, 120), 'requests': (0, 200), 'client_deadline_s': (5, 3600),
              'inference_minutes': (1, 30), 'restart_minute': (-1, 599), 'reattach_s': (0, 600), 'retry_burst': (0, 20), 'seed': (0, 1000000)}
    for k, (lo, hi) in bounds.items():
        if not is_int(p.get(k)):
            raise ValueError(k + ' must be a whole number')
        if not lo <= p[k] <= hi:
            raise ValueError(f'{k} must be between {lo} and {hi}')
    if p.get('protection') not in PROTECTIONS:
        raise ValueError('protection must be train_lock, pinned or none')
    if p.get('restart_rule') not in RESTART_RULES:
        raise ValueError('restart_rule must be until_reattach, fixed_15s or no_grace')
    if p.get('second_card') not in ('yes', 'no'):
        raise ValueError('second_card must be yes or no')
    if p['restart_minute'] >= p['training_minutes']:
        raise ValueError('restart_minute must be before the training ends (or -1 for no restart)')


def clock(s):
    return f'{s // 60:02d}:{s % 60:02d}' if s < 6000 else f'{s // 60}:{s % 60:02d}'


def arrivals(p):
    r = rng(p['seed'])
    horizon = p['training_minutes'] * 60 + 1800
    reqs = [{'id': i + 1, 't': randint(r, 0, horizon - 1), 'burst': False} for i in range(p['requests'])]
    if p['protection'] != 'none' and p['restart_minute'] >= 0:
        R = p['restart_minute'] * 60
        reqs += [{'id': p['requests'] + j + 1, 't': R + RETRY_EVERY_S * j, 'burst': True} for j in range(p['retry_burst'])]
    reqs.sort(key=lambda q: (q['t'], q['id']))
    return reqs


def protected(p, reqs):
    T = p['training_minutes'] * 60
    R = p['restart_minute'] * 60 if p['restart_minute'] >= 0 else None
    window_end = None if R is None else R + p['reattach_s']
    out = []
    for q in reqs:
        t = q['t']
        if t >= T:
            out.append((q, 'admitted after training', 0, 'served on this card'))
            continue
        in_window = R is not None and R <= t < window_end
        if in_window:
            rule = p['restart_rule']
            refuse = rule == 'until_reattach' or (rule == 'fixed_15s' and t < R + FIXED_GRACE_S)
            if not refuse:
                out.append((q, 'granted while the training re-attaches', 0, 'COLLISION: admitted onto the training card'))
                continue
            out.append((q, 'refused during restart', 0, 'served on the second card' if p['second_card'] == 'yes' else 'failed fast'))
            continue
        if p['protection'] == 'train_lock':
            out.append((q, 'refused at once', 0, 'served on the second card' if p['second_card'] == 'yes' else 'failed fast'))
            continue
        wait = T - t
        if wait <= p['client_deadline_s']:
            out.append((q, 'waited for the training to end', wait, 'served on this card'))
        else:
            out.append((q, 'timed out waiting', p['client_deadline_s'], 'served on the second card after the timeout' if p['second_card'] == 'yes' else 'failed after waiting'))
    return out, T, 0, 0


def unprotected(p, reqs):
    W = p['training_minutes'] * 60
    C = p['checkpoint_minutes'] * 60
    inf = p['inference_minutes'] * 60
    done, running_since, busy_until, finished_at = 0, 0, 0, None
    lost, interruptions, out = 0, 0, []
    for q in reqs:
        t = q['t']
        if finished_at is None and running_since is None and busy_until <= t:
            running_since = busy_until
        if finished_at is None and running_since is not None and done + (t - running_since) >= W:
            finished_at = running_since + (W - done)
            done, running_since = W, None
        if finished_at is not None:
            out.append((q, 'admitted after training', 0, 'served on this card'))
            busy_until = max(busy_until, t + inf)
        elif running_since is not None:
            progress = done + (t - running_since)
            kept = (progress // C) * C
            lost += progress - kept
            done, running_since = kept, None
            interruptions += 1
            busy_until = t + inf
            out.append((q, f'drained the training (lost {clock(progress - kept)} of work)', 0, 'served on this card'))
        else:
            busy_until = max(busy_until, t + inf)
            out.append((q, 'shared the card while the training is drained', 0, 'served on this card'))
    if finished_at is None:
        if running_since is None:
            running_since = max(busy_until, 0)
        finished_at = running_since + (W - done)
    return out, finished_at, lost, interruptions


def run(p):
    validate(p)
    reqs = arrivals(p)
    if p['protection'] == 'none':
        out, finish, lost, interruptions = unprotected(p, reqs)
    else:
        out, finish, lost, interruptions = protected(p, reqs)
    classes = {}
    for q, decision, wait, outcome in out:
        key = (decision.split(' (')[0], outcome)
        c = classes.setdefault(key, {'decision': key[0], 'outcome': outcome, 'requests': 0, 'client_wait_s': 0})
        c['requests'] += 1
        c['client_wait_s'] += wait
    waits = [w for _, _, w, _ in out]
    m = {
        'requests': len(out),
        'served_on_this_card': sum(1 for x in out if x[3] == 'served on this card'),
        'refused_at_once': sum(1 for x in out if x[1] in ('refused at once', 'refused during restart')),
        'timed_out_after_waiting': sum(1 for x in out if x[1] == 'timed out waiting'),
        'served_on_second_card': sum(1 for x in out if x[3].startswith('served on the second card')),
        'failed': sum(1 for x in out if x[3].startswith('failed')),
        'collisions_during_restart': sum(1 for x in out if x[3].startswith('COLLISION')),
        'total_client_wait_s': sum(waits),
        'mean_client_wait_s': rnd(sum(waits) / len(waits), 1) if waits else 0,
        'training_interruptions': interruptions,
        'training_work_lost_min': rnd(lost / 60, 1),
        'training_finished_at_min': rnd(finish / 60, 1),
        'training_delay_min': rnd((finish - p['training_minutes'] * 60) / 60, 1),
    }
    trace = [{'step': i + 1, 'request': f"req-{q['id']}" + (' (retry at restart)' if q['burst'] else ''), 'arrives': clock(q['t']),
              'decision': d, 'client_wait_s': w, 'outcome': o} for i, (q, d, w, o) in enumerate(out[:TRACE_LIMIT])]
    rows = sorted(classes.values(), key=lambda c: (-c['requests'], c['decision'], c['outcome']))
    return {'model_version': MODEL_VERSION, 'rows': rows, 'metrics': m, 'trace': trace, 'limits': LIMITS}


BASE = {'protection': 'train_lock', 'training_minutes': 120, 'checkpoint_minutes': 30, 'requests': 40, 'client_deadline_s': 60,
        'inference_minutes': 3, 'second_card': 'no', 'restart_minute': 50, 'reattach_s': 40, 'restart_rule': 'until_reattach',
        'retry_burst': 3, 'seed': 15}
PRESETS = {
    'training_lock': {},
    'pinned_wait_to_deadline': {'protection': 'pinned'},
    'no_protection': {'protection': 'none'},
    'no_protection_frequent_checkpoints': {'protection': 'none', 'checkpoint_minutes': 5},
    'training_lock_second_card': {'second_card': 'yes'},
    'pinned_second_card': {'protection': 'pinned', 'second_card': 'yes'},
    'restart_fixed_15s_grace': {'restart_rule': 'fixed_15s'},
    'restart_no_grace': {'restart_rule': 'no_grace'},
    'pinned_hour_deadline': {'protection': 'pinned', 'client_deadline_s': 3600},
}


def run_preset(name):
    p = dict(BASE)
    p.update(PRESETS[name])
    return run(p)
