"""A model of Kubernetes sessionAffinity: ClientIP as kube-proxy implements it. Author: Sandeep Belgavi.

What the model encodes (from kube-proxy v1.37.2 pkg/proxy/iptables and pkg/proxy/nftables):
- the affinity key is the packet's source IP when it reaches a node's Service rules, without
  the source port and without regard to which Service IP was used;
- state lives in that node's kernel (an iptables "recent" list or an nftables set with a
  timeout), so every node keeps its own table;
- each new connection refreshes the entry (iptables --rcheck --seconds N --reap and --set;
  nftables "update @set"), so the timeout is measured from the client's last new connection;
- a connection with no live entry picks an endpoint at random. Here a seeded hash stands in
  for that random choice so the numbers are reproducible.
No cluster is contacted. Pod names, nodes and addresses are synthetic.
"""
import hashlib, json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def pick(endpoints, *salt):
    h = int(hashlib.sha256('|'.join(map(str, salt)).encode()).hexdigest(), 16)
    return endpoints[h % len(endpoints)]


def simulate(endpoints, timeout_s, connections):
    """connections: list of (t_seconds, node, source_ip). Returns per-endpoint counts and details."""
    if not 0 < timeout_s <= 86400:
        raise ValueError('timeoutSeconds must be 1..86400')
    tables, counts, repicks = {}, {e: 0 for e in endpoints}, 0
    seen_by_source = {}
    for i, (t, node, src) in enumerate(sorted(connections)):
        table = tables.setdefault(node, {})
        entry = table.get(src)
        if entry and entry['ep'] in endpoints and t - entry['last'] <= timeout_s:
            ep = entry['ep']
        else:
            ep = pick(endpoints, node, src, i)
            if entry:
                repicks += 1
        table[src] = {'ep': ep, 'last': t}
        counts[ep] += 1
        seen_by_source.setdefault(src, set()).add(ep)
    split = sorted(s for s, eps in seen_by_source.items() if len(eps) > 1)
    busiest = max(counts.values())
    return {'connections': len(connections), 'distinct_keys': len(seen_by_source), 'per_endpoint': counts,
            'idle_endpoints': sum(1 for v in counts.values() if v == 0),
            'busiest_share': round(busiest / len(connections), 3),
            'sources_on_several_pods': len(split), 'repicks_after_expiry': repicks}


def scenarios():
    pods = ['orders-0', 'orders-1', 'orders-2', 'orders-3']
    out = {}
    # 40 in-cluster client pods, each on its own node's kube-proxy, 10 connections a minute apart.
    out['direct-clients'] = (pods, 10800, [(60 * k, f'node-{c % 4}', f'10.1.{c}.7') for c in range(40) for k in range(10)])
    # The same 400 requests arrive through two ingress-controller pods: only two source addresses.
    out['behind-ingress'] = (pods, 10800, [(60 * k, f'node-{c % 2}', f'10.2.{c % 2}.9') for c in range(40) for k in range(10)])
    # One office NAT address reaches a LoadBalancer Service whose cloud balancer spreads it over three nodes.
    out['lb-spreads-nodes'] = (pods, 10800, [(60 * k, f'node-{k % 3}', '203.0.113.20') for k in range(30)])
    # One client every 2 hours: the default 3 h timeout never expires; 1 h re-picks every time.
    out['slow-client-default'] = (pods, 10800, [(7200 * k, 'node-0', '10.3.0.4') for k in range(12)])
    out['slow-client-1h'] = (pods, 3600, [(7200 * k, 'node-0', '10.3.0.4') for k in range(12)])
    return out


def main():
    return {name: simulate(*args) for name, args in scenarios().items()}


if __name__ == '__main__':
    print(json.dumps(main(), indent=1))
