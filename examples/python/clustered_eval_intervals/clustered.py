"""Intervals for an eval pass rate when cases come in clusters of variants.

Author: Sandeep Belgavi. Original teaching example; seeded simulation only, no model is called.

An eval set has S scenarios with m variants each (paraphrases or small edits of one help-desk
CASE). A scenario has its own pass probability, drawn from a beta distribution, so variants of
the same scenario tend to pass or fail together. The naive interval treats all S x m rows as
independent; the cluster-robust interval uses scenario means; the cluster bootstrap resamples
scenarios. A coverage check repeats the whole experiment and counts how often each interval
contains the true mean pass probability.
"""
import math
import random

Z = 1.959963984540054
# Two-sided 95 percent Student t critical values for the degrees of freedom used here (k - 1 clusters).
T975 = {9: 2.2622, 19: 2.0930, 39: 2.0227, 399: 1.9659}


def simulate(rng, scenarios, variants, mean, concentration):
    """Returns a list of clusters, each a list of 0/1 outcomes. The true mean pass probability is `mean`."""
    a, b = mean * concentration, (1 - mean) * concentration
    clusters = []
    for _ in range(scenarios):
        p = rng.betavariate(a, b)
        clusters.append([1 if rng.random() < p else 0 for _ in range(variants)])
    return clusters


def naive(clusters):
    rows = [x for c in clusters for x in c]
    n, p = len(rows), sum(rows) / len(rows)
    se = math.sqrt(p * (1 - p) / n)
    return p, (p - Z * se, p + Z * se), se


def wilson(clusters):
    rows = [x for c in clusters for x in c]
    n, p = len(rows), sum(rows) / len(rows)
    centre = (p + Z * Z / (2 * n)) / (1 + Z * Z / n)
    half = Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / (1 + Z * Z / n)
    return p, (centre - half, centre + half)


def cluster_robust(clusters):
    """Standard error of the overall mean from scenario-level deviations (equal cluster sizes)."""
    k = len(clusters)
    means = [sum(c) / len(c) for c in clusters]
    p = sum(means) / k
    var = sum((m - p) ** 2 for m in means) / (k - 1)
    se = math.sqrt(var / k)
    return p, (p - Z * se, p + Z * se), se


def cluster_robust_t(clusters):
    """As cluster_robust, with a t critical value for k - 1 degrees of freedom (matters with few clusters)."""
    p, _, se = cluster_robust(clusters)
    t = T975.get(len(clusters) - 1, Z)
    return p, (p - t * se, p + t * se), se


def cluster_bootstrap(clusters, rng, reps=1000):
    k = len(clusters)
    means = [sum(c) / len(c) for c in clusters]
    stats = sorted(sum(means[rng.randrange(k)] for _ in range(k)) / k for _ in range(reps))
    return stats[int(0.025 * reps)], stats[int(0.975 * reps) - 1]


def icc(clusters):
    """One-way ANOVA estimator of the intra-cluster correlation for equal cluster sizes."""
    k, m = len(clusters), len(clusters[0])
    grand = sum(sum(c) for c in clusters) / (k * m)
    means = [sum(c) / m for c in clusters]
    msb = m * sum((x - grand) ** 2 for x in means) / (k - 1)
    msw = sum((y - mu) ** 2 for c, mu in zip(clusters, means) for y in c) / (k * (m - 1))
    return (msb - msw) / (msb + (m - 1) * msw) if msb + (m - 1) * msw else 0.0


def design_effect(variants, rho):
    return 1 + (variants - 1) * rho


def coverage(seed, runs, scenarios, variants, mean, concentration, boot_reps=200):
    rng = random.Random(seed)
    hits = {'naive': 0, 'wilson': 0, 'cluster_robust': 0, 'cluster_robust_t': 0, 'cluster_bootstrap': 0}
    widths = {k: 0.0 for k in hits}
    for _ in range(runs):
        cl = simulate(rng, scenarios, variants, mean, concentration)
        ivs = {'naive': naive(cl)[1], 'wilson': wilson(cl)[1], 'cluster_robust': cluster_robust(cl)[1], 'cluster_robust_t': cluster_robust_t(cl)[1],
               'cluster_bootstrap': cluster_bootstrap(cl, rng, boot_reps)}
        for k, (lo, hi) in ivs.items():
            hits[k] += lo <= mean <= hi
            widths[k] += hi - lo
    return {k: {'coverage': round(hits[k] / runs, 3), 'mean_width': round(widths[k] / runs, 3)} for k in hits}
