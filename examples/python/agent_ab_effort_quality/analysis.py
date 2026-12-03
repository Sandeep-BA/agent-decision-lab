"""Read an agent A/B comparison without mixing effort, quality and a time cap. Author: Sandeep Belgavi.

Original teaching example, standard library only. sessions.json holds SYNTHETIC agent sessions for
Belgavi's Book Store recommendation experiments: one row per session with task, condition, pass/fail,
turns, wall seconds and whether the session hit the time cap. Nothing here reproduces any published
study; the data is built to show how three reasonable pass rates can disagree.
"""
import argparse, json, random, statistics, sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent


def by(rows, *keys):
    out = defaultdict(list)
    for r in rows:
        out[tuple(r[k] for k in keys)].append(r)
    return out


def mean(xs):
    total = 0.0
    for x in xs:
        total += x
    return total / len(xs)


def pass_rates(rows, condition):
    rs = [r for r in rows if r['condition'] == condition]
    cells = by(rs, 'task')
    task_avg = mean([mean([r['passed'] for r in c]) for c in cells.values()])   # every task weighs the same
    pooled = mean([r['passed'] for r in rs])                                    # every session weighs the same
    finished = [r['passed'] for r in rs if not r['capped']]
    return {'task_averaged': round(task_avg, 3), 'pooled': round(pooled, 3),
            'finished_only': round(mean(finished), 3) if finished else None,
            'sessions': len(rs), 'capped': sum(r['capped'] for r in rs)}


def effort(rows, condition):
    rs = [r for r in rows if r['condition'] == condition]
    return {'median_turns': statistics.median(r['turns'] for r in rs),
            'median_seconds': statistics.median(r['seconds'] for r in rs),
            'cap_rate': round(sum(r['capped'] for r in rs) / len(rs), 3)}


def paired_bootstrap(rows, a, b, metric='passed', n=4000, seed=28):
    """Resample TASKS (the unit that is paired), not sessions. Returns the mean difference b - a and a 95% interval."""
    cells = by(rows, 'task', 'condition')
    tasks = sorted({r['task'] for r in rows})
    diff = {t: mean([r[metric] for r in cells[(t, b)]]) - mean([r[metric] for r in cells[(t, a)]]) for t in tasks}
    rng = random.Random(seed)
    stats = sorted(mean([diff[rng.choice(tasks)] for _ in tasks]) for _ in range(n))
    return {'difference': round(mean(list(diff.values())), 3),
            'ci95': [round(stats[int(0.025 * n)], 3), round(stats[int(0.975 * n) - 1], 3)],
            'share_below_zero': round(sum(s < 0 for s in stats) / n, 3), 'tasks': len(tasks)}


def report(rows):
    conds = sorted({r['condition'] for r in rows})
    out = {c: {'quality': pass_rates(rows, c), 'effort': effort(rows, c)} for c in conds}
    out['framed_minus_plain'] = {'pass': paired_bootstrap(rows, 'plain', 'framed'),
                                 'turns': paired_bootstrap(rows, 'plain', 'framed', metric='turns')}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()
    rows = json.loads((HERE / 'sessions.json').read_text(encoding='utf-8'))
    text = json.dumps(report(rows), indent=2)
    if a.write:
        (HERE / 'expected.json').write_text(text + '\n', encoding='utf-8')
    print(text)


if __name__ == '__main__':
    sys.exit(main())
