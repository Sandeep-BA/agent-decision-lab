"""How far a small eval subset can miss the full-benchmark score, and three ways to shrink the tail. Author: Sandeep Belgavi.

A synthetic 600-case help-desk agent benchmark with per-case difficulty. Item outcomes are simulated once with a
fixed seed (a logistic ability-minus-difficulty rule), so every subset is scored against the same full result.
Random subsets, difficulty-stratified subsets and a probe-matched choice in the spirit of arXiv 2611.00883
(draw several random candidates, keep the one whose probe-model means best match a larger pool). Not the
paper's code or data. Standard library only.
"""
import json, math, random

N_CASES, K, DRAWS = 600, 40, 10000


def build(seed=2611):
    rng = random.Random(seed)
    diff = [rng.gauss(0, 1.3) for _ in range(N_CASES)]
    models = {'probe_a': -0.6, 'probe_b': -0.1, 'probe_c': 0.4, 'current': 0.55, 'candidate': 0.75}
    outcome = {m: [1 if rng.random() < 1 / (1 + math.exp(-(a - d) * 1.7)) else 0 for d in diff] for m, a in models.items()}
    return diff, outcome


def score(outcome, idx):
    return sum(outcome[i] for i in idx) / len(idx)


def quantiles(xs, qs=(0.5, 0.9, 0.95, 0.99, 1.0)):
    s = sorted(xs)
    return {f'p{int(q * 100)}': round(s[min(len(s) - 1, int(q * len(s)) - (1 if q == 1.0 else 0))], 4) for q in qs}


def stratified(rng, diff, k):
    order = sorted(range(N_CASES), key=lambda i: diff[i])
    thirds = [order[:200], order[200:400], order[400:]]
    per = [k // 3 + (1 if j < k % 3 else 0) for j in range(3)]
    return [i for part, n in zip(thirds, per) for i in rng.sample(part, n)]


def probe_matched(rng, outcome, k, pool_mult=5, candidates=20, probes=('probe_a', 'probe_b', 'probe_c')):
    pool = rng.sample(range(N_CASES), min(N_CASES, pool_mult * k))
    ref = [score(outcome[p], pool) for p in probes]
    best, best_err = None, None
    for _ in range(candidates):
        c = rng.sample(pool, k)
        err = sum(abs(score(outcome[p], c) - r) for p, r in zip(probes, ref))
        if best is None or err < best_err:
            best, best_err = c, err
    return best


def study(seed=7):
    diff, out = build()
    full = {m: round(score(o, range(N_CASES)), 4) for m, o in out.items()}
    gap_full = full['candidate'] - full['current']
    rng = random.Random(seed)
    res = {}
    for name in ('random', 'stratified', 'probe_matched'):
        errs, flips = [], 0
        for _ in range(DRAWS if name != 'probe_matched' else DRAWS // 10):
            idx = rng.sample(range(N_CASES), K) if name == 'random' else stratified(rng, diff, K) if name == 'stratified' else probe_matched(rng, out, K)
            errs.append(abs(score(out['candidate'], idx) - full['candidate']))
            if (score(out['candidate'], idx) - score(out['current'], idx)) * gap_full <= 0:
                flips += 1
        n = len(errs)
        res[name] = {'draws': n, 'abs_error': quantiles(errs), 'share_error_over_10_points': round(sum(e > 0.10 for e in errs) / n, 4),
                     'share_ranking_not_preserved': round(flips / n, 4)}
    fixed = random.Random(1).sample(range(N_CASES), K)
    by_size = {}
    for k in (40, 100, 200):
        e = [abs(score(out['candidate'], idx) - full['candidate']) for idx in (rng.sample(range(N_CASES), k) for _ in range(2000))]
        by_size[k] = quantiles(e, (0.5, 0.95))
    return {'cases': N_CASES, 'subset_size': K, 'full_scores': full, 'full_gap_candidate_minus_current': round(gap_full, 4),
            'methods': res, 'random_by_size': by_size, 'one_fixed_subset': {'candidate': score(out['candidate'], fixed), 'current': score(out['current'], fixed)}}


if __name__ == '__main__':
    print(json.dumps(study(), indent=2))
