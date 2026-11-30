"""Why a pod is Pending while the cluster has free capacity: per-node allocatable minus requests. Author: Sandeep Belgavi.

A calculation over synthetic node and pod specs, using the documented rules: allocatable = capacity - kubeReserved
- systemReserved - hard eviction threshold (memory), and the scheduler's fit check on the sum of *requests*, not
usage. It is not kube-scheduler: no affinity, taints, topology spread, ports or volumes. Standard library only.
"""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def mi(q: str) -> int:
    """Parse the memory quantities used in the fixtures into MiB."""
    if q.endswith('Gi'):
        return int(float(q[:-2]) * 1024)
    if q.endswith('Mi'):
        return int(q[:-2])
    raise ValueError(q)


def m(q: str) -> int:
    """Parse CPU into millicores."""
    return int(q[:-1]) if q.endswith('m') else int(float(q) * 1000)


def allocatable(node: dict) -> dict:
    cap, kr, sr = node['capacity'], node['kubeReserved'], node['systemReserved']
    return {'cpu': m(cap['cpu']) - m(kr['cpu']) - m(sr['cpu']),
            'mem': mi(cap['memory']) - mi(kr['memory']) - mi(sr['memory']) - mi(node['evictionHardMemory'])}


def requested(pods: list, node: str) -> dict:
    on = [p for p in pods if p['node'] == node]
    return {'cpu': sum(m(p['cpu']) for p in on), 'mem': sum(mi(p['memory']) for p in on)}


def free_by_node(cluster: dict) -> dict:
    out = {}
    for n in cluster['nodes']:
        a, r = allocatable(n), requested(cluster['pods'], n['name'])
        out[n['name']] = {'allocatable_cpu_m': a['cpu'], 'allocatable_mem_mi': a['mem'], 'free_cpu_m': a['cpu'] - r['cpu'], 'free_mem_mi': a['mem'] - r['mem']}
    return out


def explain(cluster: dict, pod: dict) -> dict:
    """Per-node fit and a FailedScheduling-style summary."""
    need_cpu, need_mem = m(pod['cpu']), mi(pod['memory'])
    free = free_by_node(cluster)
    reasons, fits = {}, []
    for name, f in free.items():
        r = []
        if need_cpu > f['free_cpu_m']:
            r.append('Insufficient cpu')
        if need_mem > f['free_mem_mi']:
            r.append('Insufficient memory')
        reasons[name] = r
        if not r:
            fits.append(name)
    counts = {}
    for r in reasons.values():
        for x in r:
            counts[x] = counts.get(x, 0) + 1
    total = len(free)
    msg = f"0/{total} nodes are available: " + ', '.join(f'{v} {k}' for k, v in sorted(counts.items())) + '.' if not fits else f'fits on {fits[0]}'
    return {'fits_on': fits, 'per_node': reasons, 'message': msg,
            'cluster_free_cpu_m': sum(f['free_cpu_m'] for f in free.values()), 'cluster_free_mem_mi': sum(f['free_mem_mi'] for f in free.values()),
            'largest_free_cpu_m': max(f['free_cpu_m'] for f in free.values())}


def one_move_fix(cluster: dict, pod: dict):
    """Find one movable pod whose move to another node makes room for `pod`. Returns (pod, from, to) or None."""
    for p in cluster['pods']:
        if not p.get('movable'):
            continue
        for target in cluster['nodes']:
            if target['name'] == p['node']:
                continue
            trial = {'nodes': cluster['nodes'], 'pods': [dict(x, node=target['name']) if x is p else x for x in cluster['pods']]}
            free_t = free_by_node({'nodes': cluster['nodes'], 'pods': [x for x in cluster['pods'] if x is not p]})[target['name']]
            if m(p['cpu']) > free_t['free_cpu_m'] or mi(p['memory']) > free_t['free_mem_mi']:
                continue
            if explain(trial, pod)['fits_on']:
                return {'move': p['name'], 'from': p['node'], 'to': target['name'], 'then_fits_on': explain(trial, pod)['fits_on'][0]}
    return None


def usage_based_request(samples_m: list, headroom: float = 1.2) -> int:
    """Right-size a CPU request from observed usage: the 95th percentile times a headroom factor, rounded up to 50m."""
    s = sorted(samples_m)
    p95 = s[min(len(s) - 1, int(round(0.95 * (len(s) - 1))))]
    v = int(p95 * headroom)
    return v + (-v) % 50


def main():
    cluster = json.loads((HERE / 'fixtures.json').read_text(encoding='utf-8'))
    pod = cluster['pending']
    out = {'free': free_by_node(cluster), 'explain': explain(cluster, pod), 'one_move': one_move_fix(cluster, pod)}
    out['right_sized_request_m'] = usage_based_request(cluster['indexer_cpu_usage_samples_m'])
    smaller = dict(pod, cpu=f"{out['right_sized_request_m']}m")
    out['explain_right_sized'] = explain(cluster, smaller)
    print(json.dumps(out, indent=2))


if __name__ == '__main__':
    main()
