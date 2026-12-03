"""Generate the synthetic sessions.json used by analysis.py. Author: Sandeep Belgavi.

Eight synthetic tasks, two conditions. Cells hold one to three sessions (unequal, as real runs often are).
The framed condition takes more turns and more time; any session that needs more than CAP seconds is
cut off and fails. Underlying quality is the same in both conditions by construction, so any pass-rate gap
comes from the cap and from how cells are weighted.
"""
import json, random
from pathlib import Path

CAP = 1200
SESSIONS = {  # (plain, framed) sessions per task
    'T1': (3, 1), 'T2': (1, 3), 'T3': (2, 2), 'T4': (3, 1), 'T5': (1, 2), 'T6': (2, 3), 'T7': (3, 2), 'T8': (1, 1)}
SKILL = {'T1': 0.95, 'T2': 0.9, 'T3': 0.6, 'T4': 0.95, 'T5': 0.7, 'T6': 0.85, 'T7': 0.9, 'T8': 0.8}


def make(seed=1128):
    rng = random.Random(seed)
    rows = []
    for task, counts in SESSIONS.items():
        for condition, n in zip(('plain', 'framed'), counts):
            for i in range(n):
                turns = rng.randint(18, 30) + (rng.randint(5, 12) if condition == 'framed' else 0)
                need = int(turns * rng.uniform(30, 42))            # seconds the session would need to finish
                capped = need > CAP
                passed = (rng.random() < SKILL[task]) and not capped
                rows.append({'task': task, 'condition': condition, 'session': f'{task}-{condition}-{i + 1}',
                             'passed': int(passed), 'turns': turns, 'seconds': min(need, CAP), 'capped': int(capped)})
    return rows


if __name__ == '__main__':
    out = Path(__file__).resolve().parent / 'sessions.json'
    out.write_text(json.dumps(make(), indent=1) + '\n', encoding='utf-8')
    print('wrote', out)
