"""Which X-Forwarded-For entry is the client: five resolution strategies on synthetic paths.

Author: Sandeep Belgavi. Documentation-range addresses only; nothing is contacted.
The interactive lab on aicassindra.com is a port of this file and must reproduce vectors.json.
probe_frameworks.py checks the three counting strategies against werkzeug, uvicorn and Express.
"""
import itertools
import json
import sys

ADDR = {'client': '203.0.113.50', 'cdn': '198.51.100.7', 'lb': '10.0.0.5',
        'fake1': '192.0.2.66', 'fake2': '192.0.2.77'}
DEFAULTS = {'path': 'cdn_lb', 'spoof': 'one', 'lbMode': 'append', 'strategy': 'count_clamp',
            'hops': 2, 'trusted': 'lb_cdn'}
CHOICES = {'path': ('cdn_lb', 'lb', 'direct'), 'spoof': ('none', 'one', 'two'),
           'lbMode': ('append', 'overwrite'),
           'strategy': ('peer', 'count_clamp', 'count_strict', 'trusted_list', 'trust_all'),
           'trusted': ('lb', 'lb_cdn')}
TRUSTED = {'lb': [ADDR['lb']], 'lb_cdn': [ADDR['lb'], ADDR['cdn']]}
STRATEGIES = CHOICES['strategy']


def role(ip):
    if ip == ADDR['client']:
        return 'true client'
    if ip in (ADDR['fake1'], ADDR['fake2']):
        return 'spoofed'
    if ip == ADDR['cdn']:
        return 'proxy address (CDN)'
    if ip == ADDR['lb']:
        return 'proxy address (load balancer)'
    return 'unknown'


def arrive(path, spoof, lb_mode):
    header = {'none': [], 'one': [ADDR['fake1']], 'two': [ADDR['fake1'], ADDR['fake2']]}[spoof]
    hops = []
    if path == 'direct':
        return header, ADDR['client'], ['Client sends X-Forwarded-For: ' + (', '.join(header) or '(none)') + ' straight to the app.']
    h, frm = list(header), ADDR['client']
    if path == 'cdn_lb':
        h = h + [frm]
        hops.append('CDN appends the client address: ' + ', '.join(h))
        frm = ADDR['cdn']
    if lb_mode == 'overwrite':
        h = [frm]
        hops.append('Load balancer overwrites the header with its peer: ' + ', '.join(h))
    else:
        h = h + [frm]
        hops.append('Load balancer appends its peer: ' + ', '.join(h))
    return h, ADDR['lb'], hops


def resolve(header, peer, strategy, hops, trusted):
    """Return the address a strategy reports. header is left to right as received."""
    if strategy == 'peer':
        return peer
    if strategy == 'count_strict':          # werkzeug ProxyFix(x_for=N)
        return peer if hops == 0 or len(header) < hops else header[len(header) - hops]
    addrs = [peer] + header[::-1]           # nearest hop first
    if strategy == 'count_clamp':           # Express trust proxy = N
        return addrs[min(hops, len(addrs) - 1)]
    if strategy == 'trust_all':
        return header[0] if header else peer
    trusted_set = TRUSTED[trusted]          # uvicorn trusted hosts / Express list
    for a in addrs:
        if a not in trusted_set:
            return a
    return addrs[-1]


def run(**overrides):
    p = {**DEFAULTS, **overrides}
    for k, allowed in CHOICES.items():
        if p[k] not in allowed:
            raise ValueError(f'{k} must be one of {", ".join(allowed)}')
    if not isinstance(p['hops'], int) or isinstance(p['hops'], bool) or not 0 <= p['hops'] <= 4:
        raise ValueError('hops must be an integer from 0 to 4')
    trace = []

    def event(kind, detail):
        trace.append({'step': len(trace) + 1, 'kind': kind, 'detail': detail})

    path_text = {'cdn_lb': 'client, CDN, load balancer, app', 'lb': 'client, load balancer, app (CDN bypassed)',
                 'direct': 'client straight to the app'}[p['path']]
    event('setup', f"Path {path_text}; spoofed entries: {p['spoof']}; load balancer {p['lbMode']}s; strategy "
          f"{p['strategy'].replace('_', ' ', 1)}, hop count {p['hops']}, trusted {p['trusted'].replace('_', ' and ', 1)}.")
    header, peer, hops = arrive(p['path'], p['spoof'], p['lbMode'])
    for h in hops:
        event('hop', h)
    event('arrival', 'The app sees X-Forwarded-For: ' + (', '.join(header) or '(none)') + f' from socket peer {peer}.')
    ip = resolve(header, peer, p['strategy'], p['hops'], p['trusted'])
    r = role(ip)
    n = p['hops']
    why = {'peer': 'The socket peer is used; the header is ignored.',
           'count_clamp': f'Hop count {n}: walk from the socket peer through the header from the right, stopping at the leftmost entry if the header is shorter.',
           'count_strict': f'Hop count {n}: take the entry {n} from the right, or the socket peer if the header has fewer entries.',
           'trusted_list': 'Walk from the socket peer leftwards and stop at the first address not in the trusted set.',
           'trust_all': 'Trust everything: the leftmost entry wins.'}[p['strategy']]
    event('resolve', f'{why} Result: {ip} ({r}).')
    every = {s: resolve(header, peer, s, p['hops'], p['trusted']) for s in STRATEGIES}
    outcome = 'true_client' if r == 'true client' else 'spoofed_address_accepted' if r == 'spoofed' else 'proxy_address_reported'
    event('result', {'true_client': 'The real client address was found.',
                     'spoofed_address_accepted': 'A value the client wrote into the header was accepted as its address: rate limits and audit logs now key on an attacker-chosen value.',
                     'proxy_address_reported': 'A proxy address was reported: every client behind it shares one rate-limit bucket.'}[outcome])
    return {'outcome': outcome, 'bad': outcome != 'true_client', 'ip': ip, 'role': r, 'header': header,
            'peer': peer, 'all': every, 'trace': trace}


def all_inputs():
    keys = ['path', 'spoof', 'lbMode', 'strategy', 'hops', 'trusted']
    for combo in itertools.product(CHOICES['path'], CHOICES['spoof'], CHOICES['lbMode'], STRATEGIES, range(5), CHOICES['trusted']):
        yield dict(zip(keys, combo))


def main(argv):
    if argv and argv[0] == '--vectors':
        print(json.dumps([[i, run(**i)['ip']] for i in all_inputs()], separators=(',', ':')))
        return
    scenarios = {'honest': ('cdn_lb', 'none'), 'spoofed first entry': ('cdn_lb', 'one'),
                 'direct to the app': ('direct', 'one'), 'CDN bypassed': ('lb', 'one')}
    for name, (path, spoof) in scenarios.items():
        header, peer, _ = arrive(path, spoof, 'append')
        cells = [f'{s}={role(resolve(header, peer, s, 2, "lb_cdn"))}' for s in STRATEGIES]
        print(f'{name:<20} {", ".join(header):<44} peer {peer:<13} ' + '; '.join(cells))


if __name__ == '__main__':
    main(sys.argv[1:])
