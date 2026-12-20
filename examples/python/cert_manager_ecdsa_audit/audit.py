"""Find the Certificates that cert-manager 1.22 will issue differently. Reads JSON; talks to no cluster.

Author: Sandeep Belgavi.
usage: kubectl get certificates -A -o json > certs.json
       python audit.py certs.json            (without a file it reads certificates.json, the sample)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

SHIM_OWNERS = {'Ingress', 'Gateway', 'ListenerSet', 'XListenerSet'}


def findings(cert: dict) -> dict:
    """What changes at the next issuance, following the 1.21 to 1.22 upgrade guide."""
    spec = cert['spec']
    key = spec.get('privateKey') or {}
    algorithm = key.get('algorithm') or 'RSA'
    out: dict = {'curve': None, 'usages': None, 'shim': None}
    if algorithm == 'ECDSA' and not key.get('size'):
        if (key.get('rotationPolicy') or 'Always') == 'Never':
            out['curve'] = 'keeps its P-256 key; a ReusedLegacyKey event at each issuance'
        else:
            out['curve'] = 'P-256 becomes P-384 at the next issuance'
    if algorithm in ('ECDSA', 'Ed25519') and not spec.get('usages'):
        out['usages'] = 'stops requesting key encipherment'
    owners = {o.get('kind') for o in cert['metadata'].get('ownerReferences') or []} & SHIM_OWNERS
    if owners and out['curve']:
        out['shim'] = 'set the size annotation on the ' + sorted(owners)[0]
    return out


def audit(items: list[dict]) -> list[tuple]:
    """Affected Certificates, the one that renews first on top."""
    rows = []
    for cert in items:
        found = findings(cert)
        if found['curve'] or found['usages']:
            meta = cert['metadata']
            renewal = (cert.get('status') or {}).get('renewalTime') or 'unknown'
            rows.append((renewal, f"{meta['namespace']}/{meta['name']}", cert['spec']['issuerRef']['name'], found))
    return sorted(rows, key=lambda r: r[0])


def denied_by_max_size(cert: dict, max_size: int) -> bool:
    """Would a policy with this ECDSA maxSize deny the request that 1.22 sends for a new key?"""
    key = cert['spec'].get('privateKey') or {}
    if key.get('algorithm') != 'ECDSA' or key.get('rotationPolicy') == 'Never' and not key.get('size'):
        return False
    return (key.get('size') or 384) > max_size


def main() -> None:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name('certificates.json')
    items = json.loads(path.read_text(encoding='utf-8-sig'))['items']
    rows = audit(items)
    print(f'{len(rows)} of {len(items)} Certificates change')
    for renewal, name, issuer, found in rows:
        print(f'{renewal}  {name}  issuer {issuer}')
        for text in (found['curve'], found['usages'], found['shim']):
            if text:
                print('    ' + text)
    print('denied by a policy with ECDSA maxSize 256:',
          [c['metadata']['name'] for c in items if denied_by_max_size(c, 256)])


if __name__ == '__main__':
    main()
