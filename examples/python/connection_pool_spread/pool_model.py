"""Model of client-go's MinConnectionPoolSize behind a connection-level load balancer. Author: Sandeep Belgavi.

Calculations and a seeded simulation, not a measurement of a cluster. Each pool member is one connection that a
random layer 4 balancer places on one of B API servers. Requests pick the less loaded of two random members
(power of two choices), counting in-flight requests; watches stay in flight for the whole run.
"""
import argparse, json, random
from math import comb


def expected_backends(backends, connections):
    return backends * (1 - (1 - 1 / backends) ** connections)


def all_reached(backends, connections):
    return sum((-1) ** k * comb(backends, k) * ((backends - k) / backends) ** connections for k in range(backends + 1))


def simulate(backends=3, pool=6, requests=300, watches=20, seed=11, request_ticks=3):
    rng = random.Random(seed)
    placement = [rng.randrange(backends) for _ in range(pool)]
    inflight = [0] * pool
    ends = []  # (tick, member) for short requests
    peak_share = 0.0
    events = ['watch'] * watches + ['request'] * requests
    for tick, kind in enumerate(events):
        for t_end, m in [e for e in ends if e[0] <= tick]:
            inflight[m] -= 1
        ends = [e for e in ends if e[0] > tick]
        if pool == 1:
            m = 0
        else:
            i = rng.randrange(pool)
            j = rng.randrange(pool - 1)
            j += j >= i
            m = j if inflight[j] < inflight[i] else i
        inflight[m] += 1
        if kind == 'request':
            ends.append((tick + request_ticks, m))
        per_backend = [0] * backends
        for member, n in enumerate(inflight):
            per_backend[placement[member]] += n
        total = sum(per_backend)
        if total and tick >= watches:
            peak_share = max(peak_share, max(per_backend) / total)
    per_backend = [0] * backends
    for member, n in enumerate(inflight):
        per_backend[placement[member]] += n
    return {'placement': placement, 'backends_reached': len(set(placement)), 'final_inflight_per_backend': per_backend,
            'busiest_share_pct': round(100 * max(per_backend) / sum(per_backend)), 'peak_busiest_share_pct': round(100 * peak_share)}


def table():
    return [{'backends': b, 'pool': n, 'expected_reached': round(expected_backends(b, n), 2), 'all_reached': round(all_reached(b, n), 2)}
            for b, n in [(3, 1), (3, 2), (3, 3), (3, 4), (3, 6), (5, 5), (5, 10)]]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--seed', type=int, default=11)
    a = ap.parse_args()
    for row in table():
        print(row)
    print('pool=6', json.dumps(simulate(seed=a.seed)))
    print('pool=1', json.dumps(simulate(pool=1, seed=a.seed)))


if __name__ == '__main__':
    main()
