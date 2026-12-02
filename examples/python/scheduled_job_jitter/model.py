"""Scheduled jobs on many instances: peak load on a shared dependency with and without jitter. Author: Sandeep Belgavi.

An original teaching model. A fleet of identical instances runs the same hourly job (for example, each Belgavi's
Book Store shop server refreshes its stock snapshot from the central inventory service). Each run sends one
request per second for `requests_per_run` seconds. The model places every run's start second inside the hour
with one of four strategies and counts requests per second at the dependency:

- none: every instance starts at second 0 of the hour, shifted only by its own clock skew;
- random_each_run: a fresh uniform offset in [0, window) on every run (systemd RandomizedDelaySec without
  FixedRandomDelay behaves like this);
- hash_offset: a fixed offset per instance, FNV-1a of the instance name modulo the window (the idea behind
  systemd FixedRandomDelay and Jenkins H; their exact hash inputs differ);
- slotted: offset = index * window / instances, perfectly even but it needs every instance to know its index
  and the fleet size.

Integer arithmetic and a seeded mulberry32 generator make the browser lab produce identical numbers.
"""
import math

VERSION = '2026-11-19.1'
STRATEGIES = ('none', 'random_each_run', 'hash_offset', 'slotted')
TRACE_INSTANCES = 24
LIMITS = ('Synthetic fleet. Each run sends exactly one request per second and requests never fail, queue or retry, so '
          'the peak is an upper bound on demand, not a latency model. Clock skew is a fixed uniform draw per instance. '
          'The hash is FNV-1a of the instance name; systemd and Jenkins hash different inputs.')
BASE = {'strategy': 'none', 'instances': 400, 'window_s': 300, 'clock_skew_ms': 500, 'requests_per_run': 5,
        'capacity_per_s': 50, 'hours': 6, 'seed': 19}
PRESETS = {
    'no_jitter': {},
    'no_jitter_perfect_clocks': {'clock_skew_ms': 0},
    'no_jitter_skew_5s': {'clock_skew_ms': 5000},
    'random_each_run': {'strategy': 'random_each_run'},
    'hash_offset': {'strategy': 'hash_offset'},
    'slotted': {'strategy': 'slotted'},
    'hash_offset_short_window': {'strategy': 'hash_offset', 'window_s': 30},
    'hash_offset_long_jobs': {'strategy': 'hash_offset', 'requests_per_run': 60},
}


def rng(seed):
    """mulberry32, identical to the browser lab."""
    a = seed & 0xFFFFFFFF

    def imul(x, y):
        return (x * y) & 0xFFFFFFFF

    def nxt():
        nonlocal a
        a = (a + 0x6D2B79F5) & 0xFFFFFFFF
        t = imul(a ^ (a >> 15), 1 | a)
        t = ((t + imul(t ^ (t >> 7), 61 | t)) & 0xFFFFFFFF) ^ t
        return ((t ^ (t >> 14)) & 0xFFFFFFFF) / 4294967296
    return nxt


def fnv1a(text):
    h = 2166136261
    for ch in text:
        h = ((h ^ ord(ch)) * 16777619) & 0xFFFFFFFF
    return h


def _int(p, k, lo, hi):
    v = p[k]
    if isinstance(v, bool) or not isinstance(v, int):
        raise ValueError(k + ' must be a whole number')
    if not lo <= v <= hi:
        raise ValueError(f'{k} must be between {lo} and {hi}')


def validate(p):
    if p['strategy'] not in STRATEGIES:
        raise ValueError('strategy must be none, random_each_run, hash_offset or slotted')
    _int(p, 'instances', 1, 5000)
    _int(p, 'window_s', 0, 3000)
    _int(p, 'clock_skew_ms', 0, 60000)
    _int(p, 'requests_per_run', 1, 300)
    _int(p, 'capacity_per_s', 1, 100000)
    _int(p, 'hours', 1, 48)
    _int(p, 'seed', 0, 1000000)


def name(i):
    return f'shop-{i + 1:04d}'


def offsets(p, r, hour):
    """Offset in whole seconds of each instance's run in this hour (before clock skew)."""
    n, w = p['instances'], p['window_s']
    if p['strategy'] == 'none' or w == 0:
        return [0] * n
    if p['strategy'] == 'random_each_run':
        return [math.floor(r() * w) for _ in range(n)]
    if p['strategy'] == 'hash_offset':
        return [fnv1a(name(i)) % w for i in range(n)]
    return [(i * w) // n for i in range(n)]


def run(p):
    validate(p)
    r = rng(p['seed'])
    skew = [math.floor(r() * (p['clock_skew_ms'] + 1)) for _ in range(p['instances'])]
    span = 3600
    rows, trace = [], []
    over_total, peaks = 0, []
    worst = {'hour': 0, 'peak': -1, 'second': 0}
    for h in range(p['hours']):
        off = offsets(p, r, h)
        load = [0] * (span + p['requests_per_run'] + 61)
        starts = []
        for i in range(p['instances']):
            s = off[i] + (skew[i] // 1000)
            starts.append(s)
            for k in range(p['requests_per_run']):
                load[s + k] += 1
        peak = max(load)
        sec = load.index(peak)
        over = sum(1 for x in load if x > p['capacity_per_s'])
        busy = sum(1 for x in load if x > 0)
        over_total += over
        peaks.append(peak)
        if peak > worst['peak']:
            worst = {'hour': h + 1, 'peak': peak, 'second': sec}
        rows.append({'hour': h + 1, 'peak_per_s': peak, 'peak_second': sec, 'seconds_over_capacity': over,
                     'busy_seconds': busy, 'latest_start_s': max(starts)})
        if h == 0:
            for i in range(min(p['instances'], TRACE_INSTANCES)):
                trace.append(f'hour 1: {name(i)} offset {off[i]} s + clock skew {skew[i]} ms -> starts at second {starts[i]}, '
                             f'sends requests in seconds {starts[i]} to {starts[i] + p["requests_per_run"] - 1}')
        trace.append(f'hour {h + 1}: peak {peak} requests in second {sec}; {over} seconds above the capacity of '
                     f'{p["capacity_per_s"]}; {busy} seconds with any load; latest start at second {max(starts)}')
    m = {'strategy': p['strategy'], 'worst_peak_per_s': worst['peak'], 'worst_peak_hour': worst['hour'],
         'best_hour_peak_per_s': min(peaks), 'mean_hour_peak_per_s': math.floor(sum(peaks) / len(peaks) * 10 + 0.5) / 10,
         'seconds_over_capacity': over_total, 'max_start_delay_s': max(rw['latest_start_s'] for rw in rows),
         'even_spread_peak_per_s': even_peak(p)}
    if p['strategy'] == 'random_each_run':
        m['note'] = 'offsets change every run'
    else:
        m['note'] = 'offsets repeat every run'
    return {'model_version': VERSION, 'metrics': m, 'rows': rows, 'trace': trace, 'limits': LIMITS}


def even_peak(p):
    """The best possible peak if starts were spread perfectly over the window: ceil(instances * requests / span)."""
    span = max(p['window_s'], 1) + p['requests_per_run'] - 1
    return -(-p['instances'] * p['requests_per_run'] // span)


def run_preset(name_):
    p = dict(BASE)
    p.update(PRESETS[name_])
    return run(p)
