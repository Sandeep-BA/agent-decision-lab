"""Cells and shuffle sharding for a multi-tenant agent platform. Author: Sandeep Belgavi.

Every tenant gets a shard of `shard_size` workers inside one cell. A poison tenant (one whose
requests crash or wedge the workers that serve them) takes down exactly the workers in its own
shard. A tenant is DOWN when every worker in its shard is down, DEGRADED when some are.

Placement uses FNV-1a and a 32-bit PRNG instead of Python's hash(), so the same tenant lands on
the same workers in every process and in the browser lab (string hash() is salted per process).
"""
from math import comb


def fnv1a(text):
    h = 0x811C9DC5
    for b in text.encode('utf-8'):
        h ^= b
        h = (h * 0x01000193) & 0xFFFFFFFF
    return h


def mulberry32(seed):
    state = seed & 0xFFFFFFFF

    def nxt():
        nonlocal state
        state = (state + 0x6D2B79F5) & 0xFFFFFFFF
        t = state
        t = ((t ^ (t >> 15)) * (t | 1)) & 0xFFFFFFFF
        t ^= (t + (((t ^ (t >> 7)) * (t | 61)) & 0xFFFFFFFF)) & 0xFFFFFFFF
        return ((t ^ (t >> 14)) & 0xFFFFFFFF) / 4294967296
    return nxt


def place(tenant, cells, workers_per_cell, shard_size):
    """Return (cell, sorted worker indexes) for a tenant. Stable across processes."""
    h = fnv1a(tenant)
    cell = h % cells
    rnd = mulberry32(h ^ 0x9E3779B9)
    pool = list(range(workers_per_cell))
    for i in range(shard_size):  # partial Fisher-Yates
        j = i + int(rnd() * (workers_per_cell - i))
        pool[i], pool[j] = pool[j], pool[i]
    return cell, sorted(pool[:shard_size])


def exact(workers_per_cell, shard_size, cells=1):
    """Probability that another tenant shares 0..k workers with the poison tenant's shard."""
    n, k = workers_per_cell, shard_size
    total = comb(n, k)
    overlap = [comb(k, j) * comb(n - k, k - j) / total for j in range(k + 1)]
    same_cell = 1 / cells
    return {
        'distinct_shards_per_cell': total,
        'p_down': same_cell * overlap[k],
        'p_degraded': same_cell * sum(overlap[1:k]),
        'p_untouched': 1 - same_cell * sum(overlap[1:]),
    }


def blast(tenants, cells, workers_per_cell, shard_size, poison):
    """Count tenants down, degraded and untouched when each tenant in `poison` takes out its shard."""
    placed = {t: place(t, cells, workers_per_cell, shard_size) for t in tenants}
    dead = set()
    for p in poison:
        cell, ws = placed[p]
        dead.update((cell, w) for w in ws)
    down = degraded = 0
    for t, (cell, ws) in placed.items():
        if t in poison:
            continue
        hit = sum((cell, w) in dead for w in ws)
        if hit == len(ws):
            down += 1
        elif hit:
            degraded += 1
    others = len(tenants) - len(set(poison))
    return {'tenants': others, 'down': down, 'degraded': degraded, 'untouched': others - down - degraded,
            'workers_down': len(dead), 'workers_total': cells * workers_per_cell}
