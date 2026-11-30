"""Write the synthetic help-desk browser-agent traces in fixtures.json. Author: Sandeep Belgavi.

Invented step symbols for an agent that files returns on a store admin site. Successes are short;
failures fall into the loop shapes the paper describes (re-checking, typing after a parse failure,
clicking without progress). A second agent ('shift') fails differently, by searching and reading in circles.
Deterministic: fixed seed, so the file is reproducible.
"""
import json, random
from pathlib import Path

rng = random.Random(20261106)


def success():
    r = rng.random()
    if r < 0.25:    # re-checks a few times, then recovers
        s = ['NAVIGATE', 'CLICK'] + ['CLICK_VERIFY'] * rng.randint(1, 3) + ['TYPE']
    elif r < 0.40:  # one parse failure, then recovers
        s = ['NAVIGATE', 'TYPE', 'PARSE_FAIL', 'TYPE']
    elif r < 0.50:  # clicks around before finding the form
        s = ['NAVIGATE', 'CLICK', 'CLICK', 'SCROLL', 'CLICK', 'TYPE']
    else:
        s = ['NAVIGATE', 'CLICK', 'TYPE']
        if rng.random() < 0.3:
            s += ['CLICK_VERIFY']
    s += ['SUBMIT', 'STOP']
    return s


def failure():
    kind = rng.choice(['verify', 'verify', 'parse', 'click', 'late'])
    if kind == 'verify':
        s = ['NAVIGATE', 'CLICK'] + ['CLICK_VERIFY'] * rng.randint(4, 9)
    elif kind == 'parse':
        s = ['NAVIGATE', 'TYPE', 'PARSE_FAIL', 'TYPE'] + rng.choice([['PARSE_FAIL', 'TYPE'], ['CLICK', 'TYPE']]) * rng.randint(2, 5)
    elif kind == 'click':
        s = ['NAVIGATE'] + ['CLICK'] * rng.randint(6, 12)
    else:           # starts like a success, loses the form later
        s = ['NAVIGATE', 'CLICK', 'TYPE', 'SUBMIT'] + ['CLICK_VERIFY', 'SCROLL'] * rng.randint(3, 6)
    while len(s) < 30 and rng.random() < 0.8:
        s.append(rng.choice(['CLICK', 'CLICK_VERIFY', 'SCROLL', 'TYPE']))
    return s[:30]


def shift_failure():
    s = ['NAVIGATE', 'SEARCH', 'READ'] + ['SEARCH', 'READ'] * rng.randint(3, 8)
    return s[:30]


def make(n_s, n_f, fail_fn=failure):
    items = [('s', success()) for _ in range(n_s)] + [('f', fail_fn()) for _ in range(n_f)]
    rng.shuffle(items)
    return items


train = make(36, 24)
test = make(18, 12)
shift = make(18, 12, shift_failure)
to_text = lambda role, items: '\n'.join(f'{role} {lab}: ' + ' '.join(steps) for lab, steps in items)
out = {'author': 'Sandeep Belgavi', 'note': 'Synthetic traces. Step symbols are invented; no real agent or site was run.',
       'train': to_text('train', train), 'test': to_text('test', test), 'shift_test': to_text('test', shift)}
Path(__file__).with_name('fixtures.json').write_text(json.dumps(out, indent=1) + '\n', encoding='utf-8', newline='\n')
print(len(train), len(test), len(shift))
