"""Pick an agent harness per model by cost per pass, then check the winner under task resampling.
Author: Sandeep Belgavi.

Synthetic trials only: three harnesses (h_lean, h_tools, h_loop) run with two models (model_a, model_b) on 40
synthetic maintenance tasks for Belgavi's Book Store, four attempts each. The pass probabilities and costs are
invented so the arithmetic is visible; they are not FrontierHarness results and say nothing about real products.
Metric definitions follow the ones Runta published for FrontierHarness Eval v1.1 (17 November 2026):
  average cost per task = mean over tasks of the mean cost of that task's attempts
  cost per pass         = average cost per task / pass rate
and its best-value rule: lowest cost per pass, unless another harness costs at most 30% more per pass and passes
at least 5 points more often.
"""
import math
import random

HARNESSES = ('h_lean', 'h_tools', 'h_loop')
MODELS = ('model_a', 'model_b')
TASKS, ATTEMPTS = 40, 4
# (skill, steps per attempt, extra steps when failing, dollars per step) for each harness and model pair.
PAIRS = {
    ('h_lean', 'model_a'): (1.10, 14, 10, 0.020), ('h_tools', 'model_a'): (1.35, 22, 14, 0.020), ('h_loop', 'model_a'): (1.00, 30, 25, 0.020),
    ('h_lean', 'model_b'): (0.55, 16, 12, 0.006), ('h_tools', 'model_b'): (0.80, 26, 20, 0.006), ('h_loop', 'model_b'): (0.75, 20, 30, 0.006),
}


def trials(seed=18):
    rng = random.Random(seed)
    difficulty = [rng.uniform(-1.5, 2.5) for _ in range(TASKS)]
    out = []
    for (h, m), (skill, steps, extra, price) in PAIRS.items():
        for t, d in enumerate(difficulty):
            p = 1 / (1 + math.exp(-(skill * 2 - d)))
            for a in range(ATTEMPTS):
                passed = rng.random() < p
                n = steps + (0 if passed else extra) + rng.randint(-3, 3)
                out.append({'harness': h, 'model': m, 'task': t, 'attempt': a, 'passed': passed, 'cost': round(n * price, 4)})
    return out


def metrics(rows, tasks=None):
    tasks = list(range(TASKS)) if tasks is None else tasks
    by_task = {}
    for r in rows:
        by_task.setdefault(r['task'], []).append(r)
    per_task_cost, passes, n, fail_cost, total_cost = [], 0, 0, 0.0, 0.0
    for t in tasks:                                    # resampled task lists may repeat a task
        rs = by_task[t]
        per_task_cost.append(sum(r['cost'] for r in rs) / len(rs))
        passes += sum(r['passed'] for r in rs)
        n += len(rs)
        fail_cost += sum(r['cost'] for r in rs if not r['passed'])
        total_cost += sum(r['cost'] for r in rs)
    avg_cost = sum(per_task_cost) / len(per_task_cost)
    rate = passes / n
    return {'avg_cost_per_task': avg_cost, 'pass_rate': rate,
            'cost_per_pass': avg_cost / rate if rate else float('inf'),
            'failure_cost_share': fail_cost / total_cost}


def best_value(cells):
    """cells: {harness: metrics}. Runta's rule as published for v1.1."""
    cheapest = min(cells, key=lambda h: cells[h]['cost_per_pass'])
    best = cheapest
    for h, m in cells.items():
        if h == cheapest:
            continue
        if (m['cost_per_pass'] <= 1.30 * cells[cheapest]['cost_per_pass']
                and m['pass_rate'] - cells[cheapest]['pass_rate'] >= 0.05
                and m['pass_rate'] > cells[best]['pass_rate']):
            best = h
    return best


def bootstrap(all_rows, model, draws=2000, seed=7):
    rng = random.Random(seed)
    rows = {h: [r for r in all_rows if r['harness'] == h and r['model'] == model] for h in HARNESSES}
    wins = {h: 0 for h in HARNESSES}
    for _ in range(draws):
        tasks = [rng.randrange(TASKS) for _ in range(TASKS)]
        wins[best_value({h: metrics(rows[h], tasks) for h in HARNESSES})] += 1
    return {h: round(100 * w / draws, 1) for h, w in wins.items()}


def report():
    rows = trials()
    out = {'models': {}}
    for m in MODELS:
        cells = {h: metrics([r for r in rows if r['harness'] == h and r['model'] == m]) for h in HARNESSES}
        out['models'][m] = {
            'cells': {h: {k: round(v, 4) for k, v in c.items()} for h, c in cells.items()},
            'cheapest_per_task': min(cells, key=lambda h: cells[h]['avg_cost_per_task']),
            'highest_pass_rate': max(cells, key=lambda h: cells[h]['pass_rate']),
            'best_value': best_value(cells),
            'bootstrap_win_pct': bootstrap(rows, m)}
    out['trials'] = len(rows)
    return out
