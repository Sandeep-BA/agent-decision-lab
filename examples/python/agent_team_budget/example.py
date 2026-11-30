"""Reproduce published model predictions from published inputs, then rank team sizes on synthetic stats. Author: Sandeep Belgavi."""
import json
from budget import e_max, predicted_gain, break_even_mean_gap, choose_size, r3

# Means and standard deviations of one agent and one team of ten, from Table 2 of arXiv 2611.09798v1.
PUBLISHED = {
    'Graph Node Classification': ((52.1, 11.8), (79.0, 8.5), 12.7),
    'Borden Source Inversion': ((49.1, 18.9), (76.5, 19.5), 10.5),
    'Kimi-Linear Decode': ((0.724, 0.712), (1.334, 0.646), -7.2),
}
# Synthetic: a bookstore catalogue-cleanup task scored 0-100 by a checker, five pilot runs per size.
PILOT = {1: (35.0, 12.0), 5: (55.0, 11.0), 10: (62.0, 9.0), 20: (64.0, 6.0), 50: (63.0, 3.0), 100: (60.0, 0.0)}


def main():
    out = {'e_max': {n: r3(e_max(n)) for n in (1, 2, 5, 10, 20, 50, 100)}, 'published_check': {}, 'pilot_ranking_budget_100': choose_size(PILOT, 100),
           'break_even_mean_gap_sigma_10_budget_100_size_10': break_even_mean_gap(10.0, 100, 10)}
    for task, (agent, team, paper) in PUBLISHED.items():
        g = predicted_gain(agent, team, 100, 10)
        g['paper_predicted_gain_pct'] = paper
        out['published_check'][task] = g
    print(json.dumps(out, indent=2))
    return out


if __name__ == '__main__':
    main()
