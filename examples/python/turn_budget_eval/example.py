"""Report agent success at the turn limit production will use, not only at a generous one. Author: Sandeep Belgavi.

Synthetic simulation, not a model run. Two agent variants solve 200 invented help-desk tasks that each need
3 to 8 correct steps. 'steady' makes fewer mistakes per step but recovers slowly; 'recovers' makes more mistakes
but gets back on track in fewer turns (the shape arXiv 2611.06483 reports for multi-turn RL). Pass@(K,T) is the
share of tasks where at least one of K sampled runs succeeds within T turns.
"""
from __future__ import annotations

import json, math, random

T_MAX = 20
VARIANTS = {'steady': {'p_step': 0.90, 'recover_turns': (4, 7)}, 'recovers': {'p_step': 0.84, 'recover_turns': (1, 2)}}


def tasks(n=200, seed=1106):
    r = random.Random(seed)
    return [r.randint(3, 8) for _ in range(n)]


def turns_needed(steps: int, v: dict, r: random.Random) -> int:
    """Turns one run uses to finish: one per correct step, plus recovery turns after each mistake."""
    t, done = 0, 0
    while done < steps:
        t += 1
        if r.random() < v['p_step']:
            done += 1
        else:
            t += r.randint(*v['recover_turns'])
        if t > 60:
            break
    return t


def sample_runs(task_list, name, k, seed=7):
    """turns[task][sample]; the same seed per (variant, task, sample) so budgets are compared on identical runs."""
    v = VARIANTS[name]
    out = []
    for i, steps in enumerate(task_list):
        out.append([turns_needed(steps, v, random.Random(f'{seed}-{name}-{i}-{s}')) for s in range(k)])
    return out


def pass_at(runs, k, t):
    return sum(1 for samples in runs if any(x <= t for x in samples[:k])) / len(runs)


def wilson(p, n, z=1.96):
    """95% Wilson interval for a proportion."""
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return round(c - h, 3), round(c + h, 3)


def paired(runs_a, runs_b, t):
    """Per task at K=1: tasks only A solves within t, tasks only B solves. A sign test needs these, not two averages."""
    a_only = sum(1 for a, b in zip(runs_a, runs_b) if a[0] <= t < b[0])
    b_only = sum(1 for a, b in zip(runs_a, runs_b) if b[0] <= t < a[0])
    return a_only, b_only


def sign_test_p(a: int, b: int) -> float:
    """Exact two-sided sign test on discordant tasks (ties dropped)."""
    n, k = a + b, min(a, b)
    if n == 0:
        return 1.0
    tail = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return round(min(1.0, 2 * tail), 4)


def report(production_limit=6, k_values=(1, 8)):
    tl = tasks()
    runs = {n: sample_runs(tl, n, max(k_values)) for n in VARIANTS}
    budgets = sorted({round(T_MAX * f) for f in (0.25, 0.5, 0.75, 1.0)} | {production_limit})
    table = []
    for t in budgets:
        row = {'T': t, 'production': t == production_limit}
        for n in VARIANTS:
            for k in k_values:
                p = pass_at(runs[n], k, t)
                row[f'{n}@K{k}'] = round(p, 3)
            row[f'{n}@K1_ci'] = wilson(pass_at(runs[n], 1, t), len(tl))
        a, b = paired(runs['steady'], runs['recovers'], t)
        row['tasks_only_steady'], row['tasks_only_recovers'] = a, b
        row['sign_test_p'] = sign_test_p(a, b)
        row['winner_K1'] = 'steady' if row['steady@K1'] > row['recovers@K1'] else 'recovers' if row['recovers@K1'] > row['steady@K1'] else 'tie'
        table.append(row)
    return {'tasks': len(tl), 'T_max': T_MAX, 'production_limit': production_limit, 'rows': table}


if __name__ == '__main__':
    print(json.dumps(report(), indent=2))
