"""Report RSA keys in an OIDC issuer's JWKS that exceed a 4096-bit modulus.

Author: Sandeep Belgavi. Kubernetes 1.38.0 pins go-jose v4.1.9, whose
MaxRSAModulusBits is 4096; go-oidc then skips the oversized key silently.

Usage:
  python jwks_check.py --issuer https://issuer.example
  python jwks_check.py --file sample_jwks.json
"""
import argparse
import base64
import json
import sys
import urllib.request

LIMIT = 4096


def b64url_to_int(s):
    raw = base64.urlsafe_b64decode(s + '=' * (-len(s) % 4))
    return int.from_bytes(raw, 'big')


def modulus_bits(n_b64url):
    return b64url_to_int(n_b64url).bit_length()


def x5c_bits(x5c):
    """Bit lengths of RSA public keys in an x5c chain (standard base64 DER)."""
    from cryptography import x509
    from cryptography.hazmat.primitives.asymmetric import rsa
    out = []
    for der_b64 in x5c:
        cert = x509.load_der_x509_certificate(base64.b64decode(der_b64))
        pub = cert.public_key()
        out.append(pub.key_size if isinstance(pub, rsa.RSAPublicKey) else None)
    return out


def check_jwks(jwks, limit=LIMIT):
    report = []
    for key in jwks.get('keys', []):
        if key.get('kty') != 'RSA':
            report.append({'kid': key.get('kid'), 'kty': key.get('kty'), 'over_limit': False})
            continue
        bits = modulus_bits(key['n'])
        row = {'kid': key.get('kid'), 'alg': key.get('alg'), 'bits': bits,
               'over_limit': bits > limit}
        if key.get('x5c'):
            chain = x5c_bits(key['x5c'])
            row['x5c_bits'] = chain
            row['over_limit'] = row['over_limit'] or any(b and b > limit for b in chain)
        report.append(row)
    return report


def check_issuer(issuer, discovery_url=None):
    url = discovery_url or issuer.rstrip('/') + '/.well-known/openid-configuration'
    with urllib.request.urlopen(url, timeout=10) as r:
        jwks_uri = json.load(r)['jwks_uri']
    with urllib.request.urlopen(jwks_uri, timeout=10) as r:
        return check_jwks(json.load(r))


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument('--issuer')
    g.add_argument('--file')
    ap.add_argument('--discovery-url')
    a = ap.parse_args()
    if a.file:
        with open(a.file, encoding='utf-8') as f:
            report = check_jwks(json.load(f))
    else:
        report = check_issuer(a.issuer, a.discovery_url)
    for row in report:
        print(json.dumps(row))
    over = sum(r['over_limit'] for r in report)
    print(f'{over} of {len(report)} keys over the {LIMIT}-bit limit')
    return 1 if over else 0


if __name__ == '__main__':
    sys.exit(main())
