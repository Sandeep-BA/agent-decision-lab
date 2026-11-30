"""One eval of 40 scenarios x 10 variants, then a coverage check of four intervals. Author: Sandeep Belgavi."""
import json
import random
import clustered as c


def r(x):
    return round(x, 3)


def main():
    rng = random.Random(11)
    cl = c.simulate(rng, scenarios=40, variants=10, mean=0.7, concentration=4)
    p, naive_iv, naive_se = c.naive(cl)
    _, robust_iv, robust_se = c.cluster_robust(cl)
    rho = c.icc(cl)
    one = {'rows': 400, 'pass_rate': r(p), 'icc_estimate': r(rho), 'icc_true': r(1 / (4 + 1)),
           'design_effect': r(c.design_effect(10, rho)), 'effective_rows': round(400 / c.design_effect(10, rho)),
           'naive_interval': [r(x) for x in naive_iv], 'wilson_interval': [r(x) for x in c.wilson(cl)[1]],
           'cluster_robust_interval': [r(x) for x in robust_iv],
           'cluster_bootstrap_interval': [r(x) for x in c.cluster_bootstrap(cl, random.Random(12), 2000)],
           'se_ratio_robust_over_naive': r(robust_se / naive_se)}
    out = {'one_eval': one,
           'coverage_40x10_icc_0.2': c.coverage(seed=21, runs=500, scenarios=40, variants=10, mean=0.7, concentration=4),
           'coverage_400x1_independent': c.coverage(seed=22, runs=500, scenarios=400, variants=1, mean=0.7, concentration=4),
           'coverage_10x40_icc_0.2': c.coverage(seed=23, runs=500, scenarios=10, variants=40, mean=0.7, concentration=4)}
    print(json.dumps(out, indent=2))
    return out


if __name__ == '__main__':
    main()
