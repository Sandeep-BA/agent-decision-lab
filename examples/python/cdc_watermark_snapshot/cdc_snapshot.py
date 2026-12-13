"""Seeded simulation of backfilling a change stream: naive chunk reads versus DBLog-style watermarks.

Author: Sandeep Belgavi. Original teaching code. The watermark reader follows Algorithm 1 of
Andreakis and Papapanagiotou, "DBLog: A Watermark Based Change-Data-Capture Framework"
(arXiv 2010.12597). No database, Kafka or Debezium is used; the table and log are in memory.
"""
import json
import random
import sys

KEYS = list(range(1, 13))          # 12 book orders
CHUNK = 4
STATUSES = ['packed', 'shipped', 'delivered', 'returned']


class Source:
    """A table plus its transaction log. Every committed change is appended to the log in commit order."""

    def __init__(self):
        self.table = {k: (1, 'placed') for k in KEYS}      # key -> (version, status)
        self.log = []                                     # ('change', key, version, status|None) or ('wm', id)
        self.wm_counter = 0

    def write(self, rng):
        live = sorted(self.table)
        if not live:
            return
        key = rng.choice(live)
        version = self.table[key][0] + 1
        if rng.random() < 0.15:                           # a delete
            del self.table[key]
            self.log.append(('change', key, version, None))
        else:
            status = rng.choice(STATUSES)
            self.table[key] = (version, status)
            self.log.append(('change', key, version, status))

    def watermark(self):
        self.wm_counter += 1
        self.log.append(('wm', self.wm_counter))
        return self.wm_counter

    def select(self, lo, hi):
        return {k: v for k, v in self.table.items() if lo <= k < hi}


def ticks(src, rng, most):
    for _ in range(rng.randint(0, most)):
        src.write(rng)


def run_naive(seed):
    """Select each chunk and emit its rows after a short delay, beside the live stream."""
    rng, src, out = random.Random(seed), Source(), []
    emitted = 0
    def stream():
        nonlocal emitted
        for e in src.log[emitted:]:
            if e[0] == 'change':
                out.append(('stream', e[1], e[2], e[3]))
        emitted = len(src.log)
    for lo in range(1, 13, CHUNK):
        ticks(src, rng, 2); stream()
        chunk = src.select(lo, lo + CHUNK)
        ticks(src, rng, 2); stream()                      # changes committed while the rows are in flight
        out.extend(('read', k, v[0], v[1]) for k, v in sorted(chunk.items()))
    ticks(src, rng, 3); stream()
    return src, out


def run_watermark(seed, evict=True):
    """Low watermark, select, high watermark; then process the log with the in-window eviction."""
    rng, src = random.Random(seed), Source()
    windows = []
    for lo in range(1, 13, CHUNK):
        ticks(src, rng, 2)
        low = src.watermark()
        ticks(src, rng, 2)
        chunk = src.select(lo, lo + CHUNK)
        ticks(src, rng, 2)
        high = src.watermark()
        windows.append((low, high, chunk))
    ticks(src, rng, 3)
    out, by_low = [], {w[0]: w for w in windows}
    active = None
    for e in src.log:
        if e[0] == 'wm':
            if active is None and e[1] in by_low:
                low, high, chunk = by_low[e[1]]
                active = (high, dict(chunk))
            elif active is not None and e[1] == active[0]:
                out.extend(('read', k, v[0], v[1]) for k, v in sorted(active[1].items()))
                active = None
            continue
        if active is not None and evict:
            active[1].pop(e[1], None)                     # step 6: the streamed change wins
        out.append(('stream', e[1], e[2], e[3]))
    return src, out


def apply(out):
    copy = {}
    for _, key, version, status in out:
        if status is None:
            copy.pop(key, None)
        else:
            copy[key] = (version, status)
    return copy


def regressions(out):
    """Number of times a key's version goes backwards in the output."""
    last, bad = {}, 0
    for _, key, version, _ in out:
        if version < last.get(key, 0):
            bad += 1
        last[key] = max(version, last.get(key, 0))
    return bad


def check(src, out):
    copy = apply(out)
    stale = sorted(k for k in set(copy) | set(src.table) if copy.get(k) != src.table.get(k))
    return {'stale_keys': stale, 'version_regressions': regressions(out)}


def survey(seeds=500):
    res = {}
    for name, fn in [('naive', run_naive), ('watermark', run_watermark), ('watermark_without_eviction', lambda s: run_watermark(s, evict=False))]:
        checks = [check(*fn(s)) for s in range(seeds)]
        res[name] = {'seeds': seeds, 'seeds_with_stale_copy': sum(1 for c in checks if c['stale_keys']),
                     'seeds_with_version_regressions': sum(1 for c in checks if c['version_regressions'])}
    return res


def main():
    demo_seed = int(sys.argv[1]) if len(sys.argv) > 1 else 7
    result = {'demo_seed': demo_seed,
              'naive': check(*run_naive(demo_seed)),
              'watermark': check(*run_watermark(demo_seed)),
              'watermark_without_eviction': check(*run_watermark(demo_seed, evict=False)),
              'survey': survey()}
    json.dump(result, sys.stdout, indent=2)
    print()
    return result


if __name__ == '__main__':
    main()
