"""Ranking metrics. Author: Sandeep Belgavi."""


def hit_at_1(ranks):
    return sum(r == 1 for r in ranks)


def mrr(ranks):
    return round(sum(1 / r for r in ranks) / len(ranks), 4)
