"""Typed identifiers with a check symbol for agent tools. Author: Sandeep Belgavi.

Format: <type>_<body><check>, e.g. case_4K5H23Y. The body is Crockford base32. The check symbol is the
value of type and body modulo 37, so it covers the prefix as well as the characters after it.
"""
import argparse
import json
import random

ALPHABET = '0123456789ABCDEFGHJKMNPQRSTVWXYZ'
CHECKS = ALPHABET + '*~$=U'
TYPES = {'case': 1, 'ord': 2, 'ret': 3, 'cust': 4}
READ = {**{c: i for i, c in enumerate(CHECKS)}, 'O': 0, 'I': 1, 'L': 1}
BODY = 6


def mod37(type_code, values):
    r = type_code
    for v in values:
        r = (r * 32 + v) % 37
    return r


def luhn32(type_code, values):
    """Luhn mod N over the same alphabet, for comparison."""
    total, factor = 0, 2
    for v in reversed([type_code] + list(values)):
        a = factor * v
        total += a // 32 + a % 32
        factor = 3 - factor
    return (32 - total % 32) % 32


SCHEMES = {'none': None, 'luhn32': luhn32, 'mod37': mod37}


def encode(kind, number, scheme='mod37'):
    values = []
    for _ in range(BODY):
        number, d = divmod(number, 32)
        values.append(d)
    if number:
        raise ValueError('number does not fit the body')
    values.reverse()
    fn = SCHEMES[scheme]
    return f"{kind}_{''.join(ALPHABET[v] for v in values)}{CHECKS[fn(TYPES[kind], values)] if fn else ''}"


def check(text, expected, issued=(), seen=()):
    """Validate in cheap-to-expensive order and return a stable code with a hint."""
    kind, sep, rest = text.strip().partition('_')
    kind = kind.lower()
    if not sep or kind not in TYPES:
        return 'MALFORMED', f'expected {expected}_ followed by {BODY + 1} characters'
    if kind != expected:
        return 'WRONG_TYPE', f'this is a {kind} id; the argument needs a {expected} id'
    rest = rest.upper().replace('-', '')
    if len(rest) != BODY + 1 or any(c not in READ for c in rest) or any(READ[c] > 31 for c in rest[:-1]):
        return 'MALFORMED', f'expected {expected}_ followed by {BODY + 1} characters'
    values = [READ[c] for c in rest]
    if mod37(TYPES[kind], values[:-1]) != values[-1]:
        return 'BAD_CHECK', 'copy the id again from the tool result that returned it'
    canonical = f"{kind}_{''.join(ALPHABET[v] for v in values[:-1])}{CHECKS[values[-1]]}"
    if canonical not in seen:
        return 'NOT_IN_RUN', 'look the record up first; this run has not read it'
    if canonical not in issued:
        return 'NOT_FOUND', 'no such record'
    return 'OK', canonical


def error_rates(scheme, bodies=400, seed=19):
    """Undetected errors over every single-character change, adjacent swap and type swap of random bodies."""
    rng = random.Random(seed)
    fn = SCHEMES[scheme] or (lambda t, v: 0)
    miss = {'substitution': 0, 'adjacent_swap': 0, 'type_swap': 0, 'jump_swap': 0}
    total = dict.fromkeys(miss, 0)
    for _ in range(bodies):
        v = [rng.randrange(32) for _ in range(BODY)]
        want = fn(1, v)

        def trial(name, t, w):
            total[name] += 1
            miss[name] += fn(t, w) == want
        for i in range(BODY):
            for d in range(32):
                if d != v[i]:
                    trial('substitution', 1, v[:i] + [d] + v[i + 1:])
        for gap, name in ((1, 'adjacent_swap'), (2, 'jump_swap')):
            for i in range(BODY - gap):
                if v[i] != v[i + gap]:
                    w = list(v)
                    w[i], w[i + gap] = w[i + gap], w[i]
                    trial(name, 1, w)
        for t in (2, 3, 4):
            trial('type_swap', t, v)
    return {k: [miss[k], total[k]] for k in miss}


def invented_pass_rate(scheme, trials=200_000, seed=19):
    """A made-up id: random body and a random final character from the plain alphabet."""
    rng = random.Random(seed)
    fn = SCHEMES[scheme]
    if not fn:
        return 1.0
    return sum(fn(1, [rng.randrange(32) for _ in range(BODY)]) == rng.randrange(32) for _ in range(trials)) / trials


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--json', action='store_true')
    args = a.parse_args()
    case, other, order = encode('case', 154_321_987), encode('case', 154_321_988), encode('ord', 154_321_987)
    issued, seen = {case, other, order}, {case, order}
    swapped = case[:6] + case[7] + case[6] + case[8:]
    tries = [('copied exactly', case), ('lower case', case.lower()), ('two characters swapped', swapped),
             ('one character changed', case[:-2] + '9' + case[-1]), ('order id in a case argument', order),
             ('order body with a case prefix', 'case' + order[3:]), ('plain number', '154321987'),
             ('real case, never read in this run', other)]
    rows = [(n, t, check(t, 'case', issued, seen)[0]) for n, t in tries]
    rates = {s: error_rates(s) for s in SCHEMES}
    invented = {s: invented_pass_rate(s) for s in SCHEMES}
    if args.json:
        print(json.dumps({'rows': rows, 'rates': rates, 'invented': invented}, indent=1))
        return
    for n, t, code in rows:
        print(f'{n:36}{t:16}{code}')
    print()
    for s, r in rates.items():
        print(f'{s:8}' + '  '.join(f'{k}={m}/{t}' for k, (m, t) in r.items()) + f'  invented={invented[s]:.4f}')


if __name__ == '__main__':
    main()
