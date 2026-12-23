"""A teaching model of the destination policy containerd 2.4.4 applies to image pulls. Author: Sandeep Belgavi.

Derived from the containerd v2.4.4 docs/destination-policy.md and the IPv4 rules in
github.com/containerd/callscreen v0.1.0 class.go. It is not containerd code and it has not
been run against containerd: it models the documented decisions so that a pull plan can be
checked before an upgrade. IPv6, NAT64 and DNS answers with several addresses are left out.
"""
import ipaddress

# IPv4 prefixes and classes as listed in callscreen v0.1.0 class.go; longest prefix wins.
PREFIXES = [
    ('10.0.0.0/8', 'private'), ('172.16.0.0/12', 'private'), ('192.168.0.0/16', 'private'),
    ('127.0.0.0/8', 'loopback'), ('0.0.0.0/8', 'loopback'), ('169.254.0.0/16', 'link-local'),
    ('100.64.0.0/10', 'carrier-nat'),
    ('169.254.169.254/32', 'metadata'), ('168.63.129.16/32', 'metadata'), ('100.100.100.200/32', 'metadata'),
    ('192.0.0.192/32', 'metadata'), ('169.254.170.23/32', 'metadata'), ('169.254.170.2/32', 'metadata'),
    ('169.254.0.23/32', 'metadata'), ('169.254.42.42/32', 'metadata'), ('169.254.169.252/32', 'metadata'),
    ('192.0.2.0/24', 'testing'), ('198.51.100.0/24', 'testing'), ('203.0.113.0/24', 'testing'), ('198.18.0.0/15', 'testing'),
    ('224.0.0.0/4', 'reserved'), ('240.0.0.0/4', 'reserved'), ('255.255.255.255/32', 'reserved'), ('192.0.0.0/24', 'reserved'),
    ('192.88.99.2/32', 'reserved'), ('192.0.0.9/32', 'public'), ('192.0.0.10/32', 'public'),
]
TABLE = sorted(((ipaddress.ip_network(n), c) for n, c in PREFIXES), key=lambda e: -e[0].prefixlen)


def classify(ip):
    a = ipaddress.ip_address(ip)
    for net, cls in TABLE:
        if a in net:
            return cls
    return 'public'


class Pull:
    """Destination policy state for one pull: per registry host, the learned class and scheme."""

    def __init__(self, registry_scheme, registry_host, registry_port, registry_ip, enforce=True):
        self.host, self.port, self.ip = registry_host, registry_port, registry_ip
        local = registry_host in ('localhost', '127.0.0.1') and registry_port != 443
        self.allow_http = registry_scheme == 'http' or local
        self.recorded = classify(registry_ip) if _is_literal(registry_host) else None
        if registry_host == 'localhost':
            self.recorded = 'loopback'
        self.enforce = enforce
        self.log = []

    def request(self, what, scheme, host, ip, proxied=False, responds=True):
        """Decide one request. Returns 'allowed', 'denied' or 'allowed (report-only)'."""
        reasons = []
        if scheme not in ('http', 'https') or (scheme == 'http' and not self.allow_http):
            reasons.append('scheme not permitted')
        cls = classify(ip)
        if not proxied:
            exempt = host == self.host and self.recorded is None
            permitted = {'public'} | ({self.recorded} if self.recorded else set())
            if not exempt and cls not in permitted:
                reasons.append(f'class {cls} not permitted')
            if host == self.host and self.recorded is None and responds and not reasons:
                self.recorded = cls  # the first direct response teaches the class
        verdict = 'allowed' if not reasons else ('denied' if self.enforce else 'allowed (report-only)')
        self.log.append({'request': what, 'url': f'{scheme}://{host}', 'ip': ip, 'class': cls, 'proxied': proxied, 'verdict': verdict, 'why': '; '.join(reasons) or 'permitted'})
        return verdict


def layer_url(scheme, ip):
    """Image-supplied layer URLs on another server: https to a public address only."""
    ok = scheme == 'https' and classify(ip) == 'public'
    return 'fetched' if ok else 'denied, falls back to /blobs/ on the registry'


def _is_literal(host):
    try:
        ipaddress.ip_address(host)
        return True
    except ValueError:
        return False


def scenarios():
    """The topologies in the containerd document, with synthetic hosts and addresses."""
    out = {}
    p = Pull('https', 'registry.belgavi.example', 443, '34.120.10.5')
    p.request('manifest', 'https', 'registry.belgavi.example', '34.120.10.5')
    p.request('token realm', 'https', 'auth.belgavi.example', '34.120.10.9')
    p.request('blob redirect', 'https', 'blobs.belgavi.example', '10.20.0.7')
    out['public registry, private blob store'] = p.log
    p = Pull('https', 'registry.belgavi.example', 443, '34.120.10.5')
    p.request('manifest', 'https', 'registry.belgavi.example', '34.120.10.5')
    p.request('token realm', 'http', '169.254.169.254', '169.254.169.254')
    out['public registry, realm on the metadata address'] = p.log
    p = Pull('https', 'registry.internal.example', 443, '10.0.0.5')
    p.request('manifest', 'https', 'registry.internal.example', '10.0.0.5')
    p.request('blob redirect', 'https', 'store.internal.example', '192.168.1.20')
    p.request('blob redirect', 'https', 'cache.internal.example', '100.64.0.10')
    out['private registry, other private and carrier NAT'] = p.log
    p = Pull('https', 'registry.belgavi.example', 443, '34.120.10.5')
    p.request('manifest', 'https', 'registry.belgavi.example', '34.120.10.5')
    p.request('token realm', 'http', 'auth.belgavi.example', '34.120.10.9')
    out['https registry, http realm'] = p.log
    p = Pull('http', '127.0.0.1', 5000, '127.0.0.1')
    p.request('manifest', 'http', '127.0.0.1', '127.0.0.1')
    p.request('blob', 'http', '127.0.0.1', '127.0.0.1')
    out['local registry 127.0.0.1:5000'] = p.log
    p = Pull('https', 'registry.belgavi.example', 443, '34.120.10.5')
    p.request('manifest', 'https', 'registry.belgavi.example', '34.120.10.5', proxied=True)
    p.request('blob redirect (NO_PROXY)', 'https', 'blobs.internal.example', '10.20.0.7')
    out['registry through HTTPS_PROXY, NO_PROXY private blobs'] = p.log
    p = Pull('https', 'registry.internal.example', 443, '10.0.0.5')
    p.request('ping, TLS fails', 'https', 'registry.internal.example', '10.0.0.5', responds=False)
    p.request('token realm', 'https', 'auth.internal.example', '192.168.1.30')
    p.request('manifest', 'https', 'registry.internal.example', '10.0.0.5')
    p.request('token realm, again', 'https', 'auth.internal.example', '192.168.1.30')
    out['first request fails before a response'] = p.log
    p = Pull('https', 'registry.belgavi.example', 443, '34.120.10.5', enforce=False)
    p.request('manifest', 'https', 'registry.belgavi.example', '34.120.10.5')
    p.request('blob redirect', 'https', 'blobs.belgavi.example', '10.20.0.7')
    out['report-only mode'] = p.log
    return out


def main():
    for name, log in scenarios().items():
        print(name)
        for e in log:
            print('   ', e['request'], e['url'], e['ip'], e['class'], '->', e['verdict'], '(' + e['why'] + ')')
    for scheme, ip in (('https', '151.101.1.1'), ('http', '151.101.1.1'), ('https', '10.1.2.3')):
        print('layer URL', scheme, ip, '->', layer_url(scheme, ip))


if __name__ == '__main__':
    main()
