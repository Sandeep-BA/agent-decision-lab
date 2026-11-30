"""Selection bias when the best of many prompt variants is scored on the cases used to pick it. Author: Sandeep Belgavi.

Every variant has a true pass rate; each eval case is a Bernoulli draw per variant. A shared case
difficulty term (optional) makes variants agree on hard cases, as real eval sets do.
"""
import math, random


def r4(x):
    return math.floor(x * 10000 + 0.5) / 10000


def wilson(successes, n, z=1.96):
    if n == 0:
        return (0.0, 1.0)
    p = successes / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (r4(c - h), r4(c + h))


def _case_pass(rng, true_rate, difficulty, spread):
    # logit shift per case; spread 0 means independent cases
    lo = math.log(true_rate / (1 - true_rate)) - spread * difficulty
    return rng.random() < 1 / (1 + math.exp(-lo))


def one_trial(rng, true_rates, n_tune, n_hold, spread=0.0):
    diffs_tune = [rng.gauss(0, 1) for _ in range(n_tune)]
    diffs_hold = [rng.gauss(0, 1) for _ in range(n_hold)]
    tune = [sum(_case_pass(rng, t, d, spread) for d in diffs_tune) / n_tune for t in true_rates]
    best = max(range(len(true_rates)), key=lambda i: (tune[i], -i))
    hold = sum(_case_pass(rng, true_rates[best], d, spread) for d in diffs_hold) / n_hold if n_hold else None
    return best, tune[best], hold


def experiment(true_rates, n_tune=100, n_hold=300, trials=2000, seed=11, spread=0.0):
    rng = random.Random(seed)
    picked, tune_scores, hold_scores, true_of_pick = [], [], [], []
    for _ in range(trials):
        b, t, h = one_trial(rng, true_rates, n_tune, n_hold, spread)
        picked.append(b); tune_scores.append(t); hold_scores.append(h); true_of_pick.append(true_rates[b])
    best_true = max(true_rates)
    return {
        'variants': len(true_rates), 'tuning_cases': n_tune, 'held_out_cases': n_hold, 'trials': trials,
        'mean_reported_tuning_score': r4(sum(tune_scores) / trials),
        'mean_held_out_score': r4(sum(hold_scores) / trials) if n_hold else None,
        'mean_true_rate_of_pick': r4(sum(true_of_pick) / trials),
        'picked_a_truly_best_variant': r4(sum(1 for x in true_of_pick if x == best_true) / trials),
        'tuning_score_minus_true_rate': r4(sum(t - q for t, q in zip(tune_scores, true_of_pick)) / trials),
    }


def expected_max_normal(k, steps=4000):
    """E[max of k standard normals] by numerical integration (used to explain the bias)."""
    if k == 1:
        return 0.0
    lo, hi = -8.0, 8.0
    h = (hi - lo) / steps
    phi = lambda x: math.exp(-x * x / 2) / math.sqrt(2 * math.pi)
    Phi = lambda x: 0.5 * (1 + math.erf(x / math.sqrt(2)))
    f = lambda x: x * k * phi(x) * Phi(x) ** (k - 1)
    s = f(lo) + f(hi) + sum((4 if i % 2 else 2) * f(lo + i * h) for i in range(1, steps))
    return r4(s * h / 3)


def held_out_size(half_width, p=0.7, z=1.96):
    """Cases needed so a normal-approximation 95% interval is about +/- half_width."""
    return math.ceil(z * z * p * (1 - p) / (half_width * half_width))


def reuse_holdout(true_rates, n_hold=300, rounds=10, trials=1000, seed=5):
    """Each round compares all variants on the SAME held-out set and keeps the best: the holdout
    becomes a tuning set and its score inflates again."""
    rng = random.Random(seed)
    inflation = []
    for _ in range(trials):
        diffs = [rng.gauss(0, 1) for _ in range(n_hold)]
        best_seen = 0.0
        for _ in range(rounds):
            cand = [sum(_case_pass(rng, t, d, 0.0) for d in diffs) / n_hold for t in true_rates]
            best_seen = max(best_seen, max(cand))
        inflation.append(best_seen - max(true_rates))
    return r4(sum(inflation) / trials)
