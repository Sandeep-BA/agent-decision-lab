"""Termination lag in synthetic coding-agent runs, and stopping rules that act on success evidence.

Author: Sandeep Belgavi. Original teaching model; synthetic runs only, no model is called.

Each run explores, makes a first source edit, sometimes needs more attempts, and (if the task is
solvable) reaches a first correct patch, judged by hidden tests the agent never sees. After that the
agent keeps going: it verifies, explores, thinks and occasionally edits again, and an edit can break
a correct patch or repair a broken one. The agent's own tests pass on a correct patch with a given
sensitivity and on an incorrect one with a false-pass rate. Stopping rules decide when to submit:
the agent's own stop, the first passing own test, or k passing own tests in a row with no edit
between them. Optionally the harness submits the last patch that passed an own test instead of
the current one. Shape loosely follows arXiv 2611.14960 (11 November 2026); the numbers are a
toy model, not the paper's measurements.
The browser lab ports this file line for line; lab_expected.json pins both to the same output.
"""
import math

M32 = 0xFFFFFFFF
MODEL_VERSION = '2026-11-14.1'
RULES = ('agent', 'first_pass', 'k_passes')
TRACE_STEPS = 60
LIMITS = ('Synthetic trajectories with fixed step-kind shares. Real runs differ by model, framework and task, and the '
          'agent cannot see hidden tests: here its own tests are a coin with a fixed sensitivity and false-pass rate, '
          'while real own tests are correlated with the patch and with each other. Steps stand in for cost; token '
          'growth per step is not modelled.')


def rnd(x, d):
    f = 10 ** d
    return math.floor(x * f + 0.5) / f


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


def own_test(r, correct, p):
    return r() < (p['own_sensitivity'] if correct else p['false_pass'])


def trajectory(r, p):
    """List of steps: dict(kind, correct, own) where own is None except on verify steps."""
    steps = []
    first_edit = randint(r, 3, 30)
    for _ in range(first_edit - 1):
        steps.append({'kind': 'explore', 'correct': False, 'own': None})
    solvable = r() < p['p_solve']
    correct = solvable and r() < p['p_first_correct']
    steps.append({'kind': 'edit', 'correct': correct, 'own': None})
    if solvable and not correct:
        for _ in range(randint(r, 1, 4)):
            steps.append({'kind': 'verify', 'correct': False, 'own': own_test(r, False, p)})
            steps.append({'kind': 'edit', 'correct': False, 'own': None})
        steps[-1]['correct'] = True
        correct = True
    if solvable:
        lag = randint(r, 0, 2 * p['lag_mean'])
    else:
        lag = randint(r, 10, 60)
    for _ in range(lag):
        u = r()
        if u < p['edit_share']:
            if solvable:
                correct = (r() >= p['p_break']) if correct else (r() < p['p_repair'])
            steps.append({'kind': 'edit', 'correct': correct, 'own': None})
        elif u < p['edit_share'] + 0.6:
            steps.append({'kind': 'verify', 'correct': correct, 'own': own_test(r, correct, p)})
        elif u < p['edit_share'] + 0.85:
            steps.append({'kind': 'explore', 'correct': correct, 'own': None})
        else:
            steps.append({'kind': 'think', 'correct': correct, 'own': None})
    return steps[:p['budget']]


def stop_index(steps, rule, k):
    """0-based index of the step at which the rule submits."""
    if rule == 'agent':
        return len(steps) - 1
    quiet = 0
    for i, s in enumerate(steps):
        if s['kind'] == 'edit':
            quiet = 0
        if s['own'] is True:
            quiet += 1
            if rule == 'first_pass' or quiet >= k:
                return i
        elif s['own'] is False:
            quiet = 0
    return len(steps) - 1


def submitted_correct(steps, stop, keep):
    if keep:
        for i in range(stop, -1, -1):
            if steps[i]['own'] is True:
                return steps[i]['correct']
    return steps[stop]['correct']


def first_correct(steps):
    for i, s in enumerate(steps):
        if s['correct']:
            return i
    return None


def median(xs):
    if not xs:
        return None
    xs = sorted(xs)
    n = len(xs)
    return xs[n // 2] if n % 2 else rnd((xs[n // 2 - 1] + xs[n // 2]) / 2, 2)


def validate(p):
    for k in ('runs', 'lag_mean', 'budget', 'k', 'seed'):
        if not isinstance(p[k], int) or isinstance(p[k], bool):
            raise ValueError(k + ' must be a whole number')
    for k in ('p_solve', 'p_first_correct', 'edit_share', 'p_break', 'p_repair', 'own_sensitivity', 'false_pass'):
        if not isinstance(p[k], (int, float)) or isinstance(p[k], bool) or not (0 <= p[k] <= 1):
            raise ValueError(k + ' must be between 0 and 1')
    if p['edit_share'] > 0.4:
        raise ValueError('edit_share must be at most 0.4')
    if p['rule'] not in RULES:
        raise ValueError('rule must be agent, first_pass or k_passes')
    if p['keep_snapshot'] not in ('yes', 'no'):
        raise ValueError('keep_snapshot must be yes or no')
    if not (20 <= p['runs'] <= 2000):
        raise ValueError('runs must be between 20 and 2000')
    if not (0 <= p['lag_mean'] <= 80):
        raise ValueError('lag_mean must be between 0 and 80')
    if not (20 <= p['budget'] <= 250):
        raise ValueError('budget must be between 20 and 250')
    if not (1 <= p['k'] <= 5):
        raise ValueError('k must be between 1 and 5')
    if not (0 <= p['seed'] <= 1000000):
        raise ValueError('seed must be between 0 and 1000000')


def evaluate(runs, rule, k, keep):
    solved = steps_used = 0
    outcomes = []
    for steps in runs:
        stop = stop_index(steps, rule, k)
        ok = submitted_correct(steps, stop, keep)
        solved += ok
        steps_used += stop + 1
        outcomes.append(ok)
    return solved, steps_used, outcomes


def run(p):
    validate(p)
    r = rng(p['seed'])
    runs = [trajectory(r, p) for _ in range(p['runs'])]
    keep = p['keep_snapshot'] == 'yes'
    base_solved, base_steps, base_ok = evaluate(runs, 'agent', p['k'], False)
    rows = []
    chosen = None
    for rule in RULES:
        solved, used, ok = evaluate(runs, rule, p['k'], keep)
        lost = sum(1 for a, b in zip(base_ok, ok) if a and not b)
        rescued = sum(1 for a, b in zip(base_ok, ok) if b and not a)
        row = {'rule': rule + ('' if rule != 'k_passes' else ' (k=%d)' % p['k']), 'solved': solved, 'steps': used,
               'steps_saved_pct': rnd(100 * (base_steps - used) / base_steps, 1) if base_steps else 0,
               'solved_runs_lost': lost, 'unsolved_runs_rescued': rescued}
        rows.append(row)
        if rule == p['rule']:
            chosen = row
    ttfcp, tl, ntl = [], [], []
    reached = first_ok = broke_at_end = 0
    for steps, ok in zip(runs, base_ok):
        fc = first_correct(steps)
        if fc is None:
            continue
        reached += 1
        first_edit = next(i for i, s in enumerate(steps) if s['kind'] == 'edit')
        if fc == first_edit:
            first_ok += 1
        if not ok:
            broke_at_end += 1
        else:
            ttfcp.append(fc + 1)
            tl.append(len(steps) - 1 - fc)
            ntl.append((len(steps) - 1 - fc) / len(steps))
    metrics = {
        'runs': p['runs'], 'runs_reaching_a_correct_patch': reached,
        'first_edit_already_correct_pct': rnd(100 * first_ok / reached, 1) if reached else 0,
        'solved_at_agent_stop': base_solved, 'median_first_correct_step': median(ttfcp),
        'median_termination_lag_steps': median(tl),
        'median_normalized_lag_pct': rnd(100 * median(ntl), 1) if ntl else None,
        'reached_correct_but_submitted_broken': broke_at_end,
        'rule': chosen['rule'], 'solved_with_rule': chosen['solved'],
        'steps_saved_pct': chosen['steps_saved_pct'], 'solved_runs_lost': chosen['solved_runs_lost'],
        'unsolved_runs_rescued': chosen['unsolved_runs_rescued'],
    }
    trace = []
    idx = next((i for i, s in enumerate(runs) if first_correct(s) is not None), 0)
    steps = runs[idx]
    stop = stop_index(steps, p['rule'], p['k'])
    for i, s in enumerate(steps[:TRACE_STEPS]):
        note = ''
        if i == first_correct(steps):
            note = 'first correct patch'
        if i == stop:
            note = (note + '; ' if note else '') + 'rule submits here'
        trace.append({'run': idx + 1, 'step': i + 1, 'kind': s['kind'], 'hidden_tests': 'pass' if s['correct'] else 'fail',
                      'own_test': '-' if s['own'] is None else ('pass' if s['own'] else 'fail'), 'note': note})
    trace.append({'run': idx + 1, 'step': None, 'kind': 'end', 'hidden_tests': None, 'own_test': None,
                  'note': 'run %d has %d steps; the agent stops at step %d, the rule at step %d; submitted patch %s'
                          % (idx + 1, len(steps), len(steps), stop + 1,
                             'passes' if submitted_correct(steps, stop, keep) else 'fails')})
    return {'rows': rows, 'metrics': metrics, 'trace': trace, 'limits': LIMITS}


BASE = {'runs': 400, 'p_solve': 0.55, 'p_first_correct': 0.7, 'lag_mean': 20, 'edit_share': 0.05, 'p_break': 0.1,
        'p_repair': 0.6, 'own_sensitivity': 0.9, 'false_pass': 0.1, 'budget': 100, 'rule': 'k_passes', 'k': 2,
        'keep_snapshot': 'no', 'seed': 11}


def _p(**kw):
    d = dict(BASE)
    d.update(kw)
    return d


PRESETS = {
    'two_quiet_passes': _p(),
    'agent_stop_only': _p(rule='agent'),
    'first_own_pass': _p(rule='first_pass'),
    'first_pass_leaky_tests': _p(rule='first_pass', false_pass=0.35),
    'three_quiet_passes': _p(k=3),
    'keep_last_passing_snapshot': _p(rule='agent', keep_snapshot='yes'),
    'edit_heavy_lag': _p(rule='agent', edit_share=0.2, p_break=0.3),
    'edit_heavy_two_passes': _p(edit_share=0.2, p_break=0.3),
    'short_budget': _p(rule='agent', budget=40),
}


def run_preset(name):
    return run(dict(PRESETS[name]))
