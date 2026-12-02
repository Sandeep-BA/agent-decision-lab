"""Score against retrieval latency, and which build checkpoint to keep. Author: Sandeep Belgavi.

Part 1 uses the nine-task averages in Table II of AutoRAGBench (arXiv 2611.25582v1, 19 Nov 2026)
and the retrieval latencies stated in its Section VI-C. Where the paper gives a latency only as a
step or a ratio, the value is derived and marked 'derived'.

Part 2 is a synthetic build history: how picking a checkpoint by the questions the agent kept
re-checking differs from picking it on questions it never saw.
"""
import random

# name: (average score, mean retrieval latency in s, how the latency was obtained)
SYSTEMS = {
    'Naive BM25 RAG': (36.66, 0.10, 'stated'),
    'Reference RAG': (46.42, 0.35, 'stated'),
    'Gemini 3.8 Flash (OpenCode)': (48.32, 0.50, 'derived: 0.35 + about 0.15'),
    'GPT-5.6 Sol (Codex CLI)': (51.21, 0.78, 'stated as the start of the next step'),
    'GPT-6 Sol (Codex CLI)': (54.10, 0.79, 'stated'),
    'GPT-6.1 Sol (Codex CLI)': (56.08, 1.23, 'stated'),
    'GLM-5.3-Flash (Claude Code)': (49.71, 1.07, 'stated'),
    'GLM-5.3 (Claude Code)': (50.50, 1.76, 'stated'),
    'DeepSeek V4.1 Flash (DSH)': (49.41, 2.01, 'stated'),
    'GPT-5.6 Luna (Codex CLI)': (45.61, 1.02, 'derived: 2.9 x 0.35'),
    'Qwen3.8 Flash (Claude Code)': (45.95, 0.88, 'derived: 2.5 x 0.35'),
}


def frontier(systems):
    """Systems that no other system beats on both score and latency, fastest first."""
    keep = [n for n, (s, l, _) in systems.items()
            if not any(s2 >= s and l2 <= l and (s2, l2) != (s, l) for s2, l2, _ in systems.values())]
    return sorted(keep, key=lambda n: systems[n][1])


def steps(systems, names):
    out = []
    for a, b in zip(names, names[1:]):
        ds, dl = systems[b][0] - systems[a][0], systems[b][1] - systems[a][1]
        out.append({'from': a, 'to': b, 'points': round(ds, 2), 'seconds': round(dl, 2),
                    'ms_per_point': round(1000 * dl / ds, 1)})
    return out


def best_within(systems, budget_s):
    fits = [(s, -l, n) for n, (s, l, _) in systems.items() if l <= budget_s]
    return max(fits)[2] if fits else None


def build_history(seed=7, hours=6, checks_per_hour=2):
    """Synthetic: true quality climbs then slips; the re-checked set drifts up as the agent tunes to it."""
    g = random.Random(seed)
    rows, true = [], 44.0
    for i in range(hours * checks_per_hour):
        h = (i + 1) / checks_per_hour
        true += (1.4 if h <= 4 else -0.9) + g.uniform(-0.4, 0.4)
        overfit = 1.2 * i  # points of advantage on questions checked again and again
        rows.append({'hour': h, 'true': round(true, 2), 'checked': round(true + overfit + g.uniform(-0.8, 0.8), 2),
                     'fresh': round(true + g.uniform(-0.8, 0.8), 2)})
    return rows


def choose(history):
    last = history[-1]
    by_checked = max(history, key=lambda r: r['checked'])
    by_fresh = max(history, key=lambda r: r['fresh'])
    best = max(history, key=lambda r: r['true'])
    return {rule: {'hour': r['hour'], 'true_score': r['true']} for rule, r in
            (('frozen_at_deadline', last), ('best_on_rechecked_questions', by_checked),
             ('best_on_fresh_questions', by_fresh), ('oracle_best', best))}
