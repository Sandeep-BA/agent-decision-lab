"""A prefix-cache trap in a toy agent-serving model. Author: Sandeep Belgavi.

An original, seeded teaching model, not the engines measured in arXiv 2611.08902. Agent sessions
arrive (Poisson, plus an optional burst), each sends `turns` turns separated by exponential tool
calls. One FIFO server prefills one turn at a time. A turn hits the prefix cache only if its
session's KV from the previous turn is still in the pool; then it prefills only the new tokens,
otherwise the whole prompt. Starting a turn evicts least recently used idle sessions until the
turn fits. An optional client-side session cap limits how many sessions may be in the system;
when it is engaged later, sessions returning from a tool call above the cap are paused at the
client. Times are whole milliseconds. The browser lab implements the same rules.
"""
import heapq, math

LIMITS = ('Toy model: one server prefills one turn at a time, decode and batching are folded into a fixed overhead, '
          'every session has the same turn count and prompt growth, eviction is LRU over whole sessions, and a turn '
          'is a hit only when its whole previous KV is resident. It reproduces the feedback loop described in arXiv '
          '2611.08902, not its numbers, engines or GPUs.')
BASE = {'rate': 0.5, 'turns': 12, 'base_tokens': 4000, 'growth_tokens': 650, 'tool_ms': 5000,
        'prefill_per_ms': 20, 'overhead_ms': 20, 'pool_tokens': 300000, 'burst': 0, 'burst_at_s': 900,
        'burst_window_s': 60, 'cap': 0, 'cap_from_s': 0, 'horizon_s': 3600, 'seed': 1}
PRESETS = {
    'steady_no_burst': {},
    'burst_200': {'burst': 200},
    'burst_200_cap_40': {'burst': 200, 'cap': 40},
    'burst_200_cap_40_at_1800': {'burst': 200, 'cap': 40, 'cap_from_s': 1800},
    'burst_200_cap_50_at_1800': {'burst': 200, 'cap': 50, 'cap_from_s': 1800},
    'rate_04_burst_10': {'rate': 0.4, 'burst': 10},
    'rate_04_burst_20': {'rate': 0.4, 'burst': 20},
    'bigger_pool_burst_200': {'burst': 200, 'pool_tokens': 600000},
    'overload_rate_07': {'rate': 0.7},
}
WINDOW_MS = 300000
NUMS = {'rate': (0.01, 5, False), 'turns': (1, 40, True), 'base_tokens': (100, 100000, True), 'growth_tokens': (0, 20000, True),
        'tool_ms': (0, 600000, True), 'prefill_per_ms': (1, 1000, True), 'overhead_ms': (0, 10000, True),
        'pool_tokens': (1000, 10000000, True), 'burst': (0, 2000, True), 'burst_at_s': (0, 7200, True),
        'burst_window_s': (0, 3600, True), 'cap': (0, 5000, True), 'cap_from_s': (0, 7200, True),
        'horizon_s': (300, 7200, True), 'seed': (0, 1000000, True)}


def fmt(x):
    """Format a number the way JavaScript's String() does for these values."""
    return str(int(x)) if float(x).is_integer() else repr(x)


def rnd(x, d):
    f = 10 ** d
    return math.floor(x * f + 0.5) / f


class Rng:
    """mulberry32; the JavaScript lab uses the same generator."""
    def __init__(self, seed):
        self.a = seed & 0xFFFFFFFF

    def next(self):
        self.a = (self.a + 0x6D2B79F5) & 0xFFFFFFFF
        t = self.a
        t = ((t ^ (t >> 15)) * (t | 1)) & 0xFFFFFFFF
        t ^= (t + (((t ^ (t >> 7)) * (t | 61)) & 0xFFFFFFFF)) & 0xFFFFFFFF
        return ((t ^ (t >> 14)) & 0xFFFFFFFF) / 4294967296

    def exp_ms(self, mean_ms):
        return max(1, round(-mean_ms * math.log(1 - self.next())))


def validate(fields):
    f = dict(BASE, **fields)
    p = {}
    for k, (lo, hi, whole) in NUMS.items():
        v = f[k]
        if isinstance(v, str):
            try:
                v = float(v.strip())
            except ValueError:
                raise ValueError(f'{k} must be a number')
        if isinstance(v, bool) or not isinstance(v, (int, float)) or v != v:
            raise ValueError(f'{k} must be a number')
        if whole and v != int(v):
            raise ValueError(f'{k} must be a whole number')
        if v < lo or v > hi:
            raise ValueError(f'{k} must be between {lo} and {hi}')
        p[k] = int(v) if whole else float(v)
    largest = p['base_tokens'] + (p['turns'] - 1) * p['growth_tokens'] + 100
    if largest > p['pool_tokens']:
        raise ValueError(f'pool_tokens must hold the largest turn ({largest} tokens)')
    if p['burst_at_s'] > p['horizon_s'] or p['cap_from_s'] > p['horizon_s']:
        raise ValueError('burst_at_s and cap_from_s must be within the horizon')
    if (p['rate'] * p['horizon_s'] + p['burst']) * p['turns'] > 150000:
        raise ValueError('expected turns (rate x horizon + burst) x turns must be at most 150,000')
    return p


def capacities(p):
    """Sessions per second the server can finish if every follow-up turn hits, or if every turn misses."""
    pre = lambda n: p['overhead_ms'] + -(-n // p['prefill_per_ms'])
    prompts = [p['base_tokens'] + k * p['growth_tokens'] for k in range(p['turns'])]
    hit_ms = pre(prompts[0]) + (p['turns'] - 1) * pre(p['growth_tokens'])
    miss_ms = sum(pre(n) for n in prompts)
    return rnd(1000 / hit_ms, 3), rnd(1000 / miss_ms, 3)


def run(fields):
    p = validate(fields)
    rng = Rng(p['seed'])
    H = p['horizon_s'] * 1000
    arrivals, t = [], 0
    while True:
        t += rng.exp_ms(1000 / p['rate'])
        if t >= H:
            break
        arrivals.append(t)
    for i in range(p['burst']):
        arrivals.append(p['burst_at_s'] * 1000 + (i * p['burst_window_s'] * 1000) // p['burst'])
    arrivals.sort()
    tools = [[rng.exp_ms(p['tool_ms']) if p['tool_ms'] else 0 for _ in range(p['turns'])] for _ in arrivals]
    n = len(arrivals)
    ev, seq = [], 0
    for sid, a in enumerate(arrivals):
        heapq.heappush(ev, (a, seq, 0, sid)); seq += 1
    turn = [0] * n
    resident, used = {}, 0
    client_q, fifo = [], []
    qh = 0  # head index of fifo
    busy, busy_need = None, 0
    in_system = 0
    windows = {}
    stats = {'hits': 0, 'misses': 0, 'completed': 0, 'paused': 0, 'client_wait_ms': 0, 'admitted': 0}
    trace = []
    cap_from = p['cap_from_s'] * 1000
    if p['burst']:
        trace.append({'t_s': p['burst_at_s'], 'event': 'burst', 'detail': f"{p['burst']} sessions arrive within {p['burst_window_s']} s"})
    if p['cap']:
        trace.append({'t_s': p['cap_from_s'], 'event': 'cap engaged', 'detail': f"at most {p['cap']} sessions in the system; others wait at the client"})

    def w(now):
        return windows.setdefault(now // WINDOW_MS, {'hits': 0, 'misses': 0, 'completed': 0, 'max_queue': 0})

    def admit(now):
        nonlocal in_system
        while client_q and (p['cap'] == 0 or now < cap_from or in_system < p['cap']):
            sid, since = client_q.pop(0)
            in_system += 1
            stats['client_wait_ms'] += now - since
            stats['admitted'] += 1
            fifo.append(sid)

    def start(now):
        nonlocal busy, busy_need, used, qh, seq
        if busy is not None or qh >= len(fifo):
            return
        sid = fifo[qh]; qh += 1
        prompt = p['base_tokens'] + turn[sid] * p['growth_tokens']
        need = prompt + 100
        if sid in resident:
            used -= resident.pop(sid)[0]
            new = p['growth_tokens'] if turn[sid] else prompt
            hit = True
        else:
            new, hit = prompt, False
        if turn[sid]:
            stats['hits' if hit else 'misses'] += 1
            w(now)['hits' if hit else 'misses'] += 1
        while used + need > p['pool_tokens'] and resident:
            victim = min(resident, key=lambda s: (resident[s][1], s))
            used -= resident.pop(victim)[0]
        busy, busy_need = sid, need
        heapq.heappush(ev, (now + p['overhead_ms'] + -(-new // p['prefill_per_ms']), seq, 1, sid)); seq += 1

    while ev:
        now, _, kind, sid = heapq.heappop(ev)
        if now > H:
            break
        if kind == 0:      # arrival at the client
            client_q.append((sid, now)); admit(now)
        elif kind == 1:    # turn finished
            busy = None
            turn[sid] += 1
            if turn[sid] >= p['turns']:
                stats['completed'] += 1; in_system -= 1
                w(now)['completed'] += 1
                admit(now)
            else:
                resident[sid] = (busy_need, now); used += busy_need
                heapq.heappush(ev, (now + tools[sid][turn[sid]], seq, 2, sid)); seq += 1
        else:              # back from a tool call
            if p['cap'] and now >= cap_from and in_system > p['cap']:
                in_system -= 1; stats['paused'] += 1
                client_q.append((sid, now)); admit(now)
            else:
                fifo.append(sid)
        start(now)
        q = len(fifo) - qh
        if q > w(now)['max_queue']:
            w(now)['max_queue'] = q
    rows = []
    state = 'good'
    for k in range(H // WINDOW_MS):
        x = windows.get(k, {'hits': 0, 'misses': 0, 'completed': 0, 'max_queue': 0})
        tot = x['hits'] + x['misses']
        frac = rnd(x['hits'] / tot, 3) if tot else None
        rows.append({'window': f'{k * 300}-{(k + 1) * 300} s', 'follow_up_turns': tot, 'hit_fraction': frac,
                     'completed': x['completed'], 'max_queue': x['max_queue']})
        if frac is not None:
            if state == 'good' and frac < 0.5:
                state = 'missing'
                trace.append({'t_s': k * 300, 'event': 'reuse lost', 'detail': f'window {k * 300}-{(k + 1) * 300} s: {fmt(frac)} of follow-up turns hit; queue peaked at {x["max_queue"]}'})
            elif state == 'missing' and frac >= 0.5:
                state = 'good'
                trace.append({'t_s': k * 300, 'event': 'reuse restored', 'detail': f'window {k * 300}-{(k + 1) * 300} s: {fmt(frac)} of follow-up turns hit'})
    trace.sort(key=lambda e: e['t_s'])
    hit_cap, miss_cap = capacities(p)
    last = rows[-1]['hit_fraction'] if rows else None
    tot = stats['hits'] + stats['misses']
    metrics = {
        'completed_sessions': stats['completed'],
        'follow_up_hit_fraction': rnd(stats['hits'] / tot, 3) if tot else 0,
        'last_window_hit_fraction': last if last is not None else 0,
        'sessions_in_system_end': in_system,
        'turns_queued_end': len(fifo) - qh,
        'waiting_at_client_end': len(client_q),
        'paused_sessions': stats['paused'],
        'mean_client_wait_s': rnd(stats['client_wait_ms'] / max(1, stats['admitted']) / 1000, 1),
        'all_hit_capacity_per_s': hit_cap,
        'all_miss_capacity_per_s': miss_cap,
        'offered_sessions': n,
        'trapped': 'yes' if (last is not None and last < 0.5) else 'no',
    }
    trace.append({'t_s': p['horizon_s'], 'event': 'end', 'detail': f"{stats['completed']} sessions completed, {in_system} in the system, {len(client_q)} waiting at the client, last window hit fraction {fmt(metrics['last_window_hit_fraction'])}"})
    return {'rows': rows, 'metrics': metrics, 'trace': trace, 'limits': LIMITS}


def run_preset(name):
    return run(dict(BASE, **PRESETS[name]))


if __name__ == '__main__':
    for name in PRESETS:
        r = run_preset(name)
        print(name, r['metrics'], [x['hit_fraction'] for x in r['rows']])
