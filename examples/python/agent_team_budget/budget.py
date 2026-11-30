"""Splitting a fixed agent budget into teams with the normal best-of-n model. Author: Sandeep Belgavi.

Model (as stated in arXiv 2611.09798, section 4.1): if one sample (an agent or a team) scores
N(mu, sigma) and samples are independent, the expected best of n samples is mu + sigma * e(n),
where e(n) is the expected maximum of n standard normals. A budget of B agents buys B / k teams of
size k. This file only evaluates that formula; it does not run agents.
"""
import math


def r3(x):
    return math.floor(x * 1000 + 0.5) / 1000


def e_max(n, steps=4000):
    """Expected maximum of n independent standard normals (Simpson's rule on [-8, 8])."""
    if n < 1:
        raise ValueError('n must be at least 1')
    if n == 1:
        return 0.0
    lo, hi = -8.0, 8.0
    h = (hi - lo) / steps
    phi = lambda x: math.exp(-x * x / 2) / math.sqrt(2 * math.pi)
    Phi = lambda x: 0.5 * (1 + math.erf(x / math.sqrt(2)))
    f = lambda x: x * n * phi(x) * Phi(x) ** (n - 1)
    s = f(lo) + f(hi) + sum((4 if i % 2 else 2) * f(lo + i * h) for i in range(1, steps))
    return s * h / 3


def expected_best(mu, sigma, budget, size):
    if budget % size:
        raise ValueError('budget must be a multiple of the team size')
    return mu + sigma * e_max(budget // size)


def predicted_gain(agent, team, budget, size):
    """Relative gain of best-of-(budget/size) teams over best-of-budget single agents."""
    a = expected_best(agent[0], agent[1], budget, 1)
    t = expected_best(team[0], team[1], budget, size)
    return {'best_of_agents': r3(a), 'best_of_teams': r3(t), 'gain_pct': r3(100 * (t / a - 1))}


def break_even_mean_gap(sigma, budget, size):
    """Mean advantage a team of `size` needs to match best-of-budget agents with equal sigma."""
    return r3(sigma * (e_max(budget) - e_max(budget // size)))


def choose_size(stats, budget):
    """stats: {size: (mu, sigma)} measured on your own task. Returns sizes ranked by the model."""
    rows = []
    for size, (mu, sigma) in sorted(stats.items()):
        if budget % size == 0:
            rows.append({'team_size': size, 'teams': budget // size, 'mean': mu, 'sd': sigma,
                         'expected_best': r3(expected_best(mu, sigma, budget, size))})
    return sorted(rows, key=lambda r: -r['expected_best'])
