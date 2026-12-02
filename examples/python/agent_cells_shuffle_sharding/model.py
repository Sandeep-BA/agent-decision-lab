"""Reference model for the lab 'Cells and shuffle sharding: how far one bad tenant reaches'. Author: Sandeep Belgavi.

Same rules as aicassindra.com labs/_shared/daily-20261120-model.js (cells); a parity test checks both
agree on every preset and on seeded random inputs. Floating-point steps are written in the same
order in both languages so results match bit for bit.
"""
import math

from cells import fnv1a, mulberry32

VERSION = '2026-11-20.1'
TRACE = 40
LIMITS = ('Synthetic tenants and workers. A worker is either up or down, and a poison tenant takes down exactly the '
          'workers in its shard; real overload is gradual and can spread through shared queues, caches or databases '
          'that this model leaves out. Placement is FNV-1a of the tenant id plus a seeded shuffle.')
BASE = {'tenants': 1000, 'cells': 1, 'workers_per_cell': 16, 'shard_size': 2, 'poison': 1, 'retry': 'yes', 'seed': 20}
PRESETS = {
    'shared_pool': {'workers_per_cell': 16, 'shard_size': 16},
    'four_cells': {'cells': 4, 'workers_per_cell': 4, 'shard_size': 4},
    'shuffle_k2': {},
    'cells_and_shuffle': {'cells': 2, 'workers_per_cell': 8, 'shard_size': 2},
    'two_poison_tenants': {'poison': 2},
    'no_retry_inside_shard': {'retry': 'no'},
    'larger_fleet': {'tenants': 5000, 'cells': 4, 'workers_per_cell': 32, 'shard_size': 4, 'poison': 3},
}


def r2(x):
    return math.floor(x * 100 + 0.5) / 100


def comb(n, k):
    c = 1.0
    for i in range(1, k + 1):
        c = c * (n - k + i) / i
    return c


def tenant(i):
    return 'T-' + str(i + 1).zfill(4)


def validate(p):
    def intin(k, lo, hi):
        if not isinstance(p.get(k), int) or isinstance(p.get(k), bool):
            raise ValueError(k + ' must be a whole number')
        if not lo <= p[k] <= hi:
            raise ValueError(f'{k} must be between {lo} and {hi}')
    intin('tenants', 2, 5000); intin('cells', 1, 64); intin('workers_per_cell', 1, 256)
    intin('shard_size', 1, p['workers_per_cell']); intin('poison', 1, min(10, p['tenants'] - 1)); intin('seed', 0, 1000000)
    if p.get('retry') not in ('yes', 'no'):
        raise ValueError('retry must be yes or no')


def place(name, p):
    h = fnv1a(name)
    rnd = mulberry32((h ^ 0x9E3779B9) & 0xFFFFFFFF)
    pool = list(range(p['workers_per_cell']))
    for i in range(p['shard_size']):
        j = i + int(rnd() * (p['workers_per_cell'] - i))
        pool[i], pool[j] = pool[j], pool[i]
    return h % p['cells'], sorted(pool[:p['shard_size']])


def run(p):
    validate(p)
    n, k, cells = p['workers_per_cell'], p['shard_size'], p['cells']
    names = [tenant(i) for i in range(p['tenants'])]
    placed = [place(t, p) for t in names]
    r = mulberry32(p['seed'])
    poison = []
    while len(poison) < p['poison']:
        i = int(r() * p['tenants'])
        if i not in poison:
            poison.append(i)
    dead = set()
    trace = []
    for i in poison:
        cell, ws = placed[i]
        dead.update((cell, w) for w in ws)
        trace.append(f'poison tenant {names[i]} sits in cell {cell} on workers {ws}; those {len(ws)} workers go down')
    per_cell = [{'cell': c, 'tenants': 0, 'down': 0, 'degraded': 0, 'workers_down': sum((c, w) in dead for w in range(n))} for c in range(cells)]
    down = degraded = 0
    fail_share = 0.0
    for i, (cell, ws) in enumerate(placed):
        per_cell[cell]['tenants'] += 1
        if i in poison:
            continue
        hit = sum((cell, w) in dead for w in ws)
        if hit == k:
            down += 1; per_cell[cell]['down'] += 1
            fail_share = fail_share + 1.0
            state = 'DOWN: every worker in its shard is down'
        elif hit:
            degraded += 1; per_cell[cell]['degraded'] += 1
            if p['retry'] == 'no':
                fail_share = fail_share + hit / k
            state = f'DEGRADED: {hit} of {k} workers down' + ('; retries on the others succeed' if p['retry'] == 'yes' else f'; {hit} in {k} requests fail')
        else:
            continue
        if len(trace) < TRACE:
            trace.append(f'{names[i]} in cell {cell} on workers {ws}: {state}')
    others = p['tenants'] - len(poison)
    total = comb(n, k)
    p_down = comb(k, k) * comb(n - k, 0) / total / cells
    p_any = 0.0
    for j in range(1, k + 1):
        p_any = p_any + comb(k, j) * comb(n - k, k - j) / total
    p_any = p_any / cells
    metrics = {
        'other_tenants': others, 'down': down, 'degraded': degraded, 'untouched': others - down - degraded,
        'workers_down': len(dead), 'workers_total': cells * n, 'distinct_shards_per_cell': round(total) if total < 1e15 else None,
        'exact_pct_down_one_poison': r2(100 * p_down), 'exact_pct_touched_one_poison': r2(100 * p_any),
        'pct_requests_failing': r2(100 * fail_share / others),
    }
    return {'model_version': VERSION, 'metrics': metrics, 'rows': per_cell, 'trace': trace, 'limits': LIMITS}


def run_preset(name):
    return run(dict(BASE, **PRESETS[name]))
