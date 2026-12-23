"""An agent reserves books through a cache that was built for a dashboard. Author: Sandeep Belgavi.

Synthetic working day at Belgavi's Book Store: each book's stock changes now and then (sales
at the counter, deliveries), and an agent answers reservation requests. It reads the stock
through a read-through cache with a time to live, decides, and reserves. Four policies:

  cache           use whatever the cache returns
  max_age         re-read the source when the cached value is older than max_age minutes
  check_at_write  use the cache to decide, but reserve with a conditional write at the source
  source          always read the source

Only integers and one linear congruential generator are used, so the JavaScript lab gives
the same numbers (see vectors.json).
"""
import json
import sys

POLICIES = ['cache', 'max_age', 'check_at_write', 'source']
DEFAULTS = {'books': 40, 'changeEvery': 30, 'ttl': 15, 'requests': 400, 'maxAge': 2, 'policy': 'cache', 'seed': 11, 'traceRequest': 1}
DAY = 480


class Rand:
    def __init__(self, seed):
        self.x = seed % 4294967296

    def next(self, n):
        self.x = (1664525 * self.x + 1013904223) % 4294967296
        return self.x % n


def check(p):
    limits = {'books': (1, 200), 'changeEvery': (1, 480), 'ttl': (0, 480), 'requests': (1, 2000), 'maxAge': (0, 480), 'seed': (1, 9999), 'traceRequest': (1, 2000)}
    for k, (lo, hi) in limits.items():
        if not isinstance(p[k], int) or not lo <= p[k] <= hi:
            raise ValueError(f'{k} must be an integer from {lo} to {hi}')
    if p['policy'] not in POLICIES:
        raise ValueError('policy must be one of ' + ', '.join(POLICIES))
    if p['traceRequest'] > p['requests']:
        raise ValueError('the traced request must be one of the requests')


def simulate(inp):
    p = {**DEFAULTS, **inp}
    check(p)
    r = Rand(p['seed'])
    stock = [r.next(4) for _ in range(p['books'])]
    next_change = [1 + r.next(2 * p['changeEvery']) for _ in range(p['books'])]
    reqs = sorted((r.next(DAY), r.next(p['books'])) for _ in range(p['requests']))
    cache = {}
    m = {'stale': 0, 'wrong_promise': 0, 'missed': 0, 'late_refusal': 0, 'source_reads': 0, 'promised': 0, 'changes': 0}
    detail = None
    t = 0
    for n, (minute, book) in enumerate(reqs, 1):
        while t <= minute:  # changes at the counter happen before requests in the same minute
            for b in range(p['books']):
                if next_change[b] == t:
                    stock[b] = r.next(4)
                    next_change[b] = t + 1 + r.next(2 * p['changeEvery'])
                    m['changes'] += 1
            t += 1
        entry = cache.get(book)
        age = None if entry is None else minute - entry[1]
        expired = entry is None or age >= p['ttl']
        if p['policy'] == 'source' or (p['policy'] == 'max_age' and (expired or age > p['maxAge'])) or expired:
            cache[book] = (stock[book], minute)
            m['source_reads'] += 1
            how = 'source read'
        else:
            how = f'cached {age} min ago'
        seen = cache[book][0]
        if seen != stock[book]:
            m['stale'] += 1
        if seen > 0:
            if p['policy'] == 'check_at_write' and stock[book] == 0:
                m['late_refusal'] += 1
                outcome = 'reservation refused by the source: no copy left'
            elif stock[book] == 0:
                m['wrong_promise'] += 1
                outcome = 'promised a copy that does not exist'
            else:
                stock[book] -= 1
                m['promised'] += 1
                outcome = 'reserved'
        else:
            if stock[book] > 0:
                m['missed'] += 1
                outcome = 'refused although a copy was there'
            else:
                outcome = 'refused, none left'
        if n == p['traceRequest']:
            detail = {'minute': minute, 'book': book + 1, 'read': how, 'seen': seen, 'actual': stock[book] if outcome != 'reserved' else stock[book] + 1, 'outcome': outcome}
    return {**m, 'requests': p['requests'], 'detail': detail}


def compare(inp):
    return {pol: {k: v for k, v in simulate({**inp, 'policy': pol}).items() if k != 'detail'} for pol in POLICIES}


def main():
    inp = json.loads(sys.argv[1]) if len(sys.argv) > 1 else {}
    for pol, m in compare(inp).items():
        print(f'{pol:15}', m)
    for ttl in (0, 5, 15, 60):
        m = simulate({**inp, 'ttl': ttl})
        print(f'cache, ttl {ttl:2}: wrong promises {m["wrong_promise"]}, missed {m["missed"]}, source reads {m["source_reads"]}')


if __name__ == '__main__':
    main()
