"""Write sample_jwks.json: synthetic moduli, not real keys. Author: Sandeep Belgavi.

The moduli are odd numbers with an exact bit length. They are good for
checking sizes only; nothing can be signed or verified with them.
"""
import base64
import json
import os


def synthetic_n(bits, leading_zero=False):
    n = (1 << (bits - 1)) | 1
    raw = n.to_bytes((bits + 7) // 8, 'big')
    if leading_zero:
        raw = b'\x00' + raw
    return base64.urlsafe_b64encode(raw).rstrip(b'=').decode()


def jwk(kid, bits, **kw):
    return {'kty': 'RSA', 'kid': kid, 'alg': 'RS256', 'use': 'sig', 'e': 'AQAB',
            'n': synthetic_n(bits, **kw)}


def sample():
    return {'keys': [
        jwk('bookstore-2025', 2048),
        jwk('bookstore-2026', 8192),
        jwk('bookstore-edge-4096', 4096),
        jwk('bookstore-boundary-4097', 4097),
        jwk('bookstore-padded-2048', 2048, leading_zero=True),
        {'kty': 'EC', 'kid': 'bookstore-ec', 'crv': 'P-256', 'alg': 'ES256'},
    ]}


if __name__ == '__main__':
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sample_jwks.json')
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(sample(), f, indent=2)
        f.write('\n')
    print('wrote', path)
