"""Author: Sandeep Belgavi. Audit a PEM CA bundle and server certificate for validity before a restart.

Original example for the Valkey 9.2.1 article. Valkey 9.2.0 refused to configure TLS when any loaded
certificate, including an expired retired root still present in tls-ca-cert-file, was outside its
validity period; 9.2.1 (released 2026-11-25) restores the 9.1 loading behaviour (PR 5550). This script
does not run Valkey. It lists every certificate in a bundle with its validity window and reports:

  * which certificates were outside their validity period at the check time,
  * whether 9.2.0's load-time check would have aborted TLS configuration,
  * whether the server certificate itself is expired or close to expiry, which 9.2.1 no longer
    stops at load time, so you must catch it yourself.

`--make-fixtures DIR` writes a synthetic bundle (an expired retired root plus the current root) and a
server certificate, all generated locally with throwaway keys.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import sys
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID

UTC = dt.timezone.utc


def load_pem_bundle(data: bytes) -> list[x509.Certificate]:
    certs = x509.load_pem_x509_certificates(data)
    if not certs:
        raise ValueError('no certificates found')
    return certs


def describe(cert: x509.Certificate, now: dt.datetime) -> dict:
    nb, na = cert.not_valid_before_utc, cert.not_valid_after_utc
    state = 'not yet valid' if now < nb else 'expired' if now > na else 'valid'
    return {'subject': cert.subject.rfc4514_string(), 'not_before': nb.isoformat(), 'not_after': na.isoformat(),
            'state': state, 'days_left': math.ceil((na - now).total_seconds() / 86400)}


def audit(ca_bundle: bytes, server_cert: bytes, now: dt.datetime, warn_days: int = 21) -> dict:
    cas = [describe(c, now) for c in load_pem_bundle(ca_bundle)]
    server = describe(load_pem_bundle(server_cert)[0], now)
    invalid_cas = [c for c in cas if c['state'] != 'valid']
    aborts_920 = bool(invalid_cas) or server['state'] != 'valid'
    findings = []
    for c in invalid_cas:
        findings.append(f'CA {c["subject"]} is {c["state"]}: Valkey 9.2.0 aborts TLS configuration; 9.2.1 loads it and OpenSSL will not chain through it. Remove it from the bundle.')
    if server['state'] != 'valid':
        findings.append(f'server certificate is {server["state"]}: 9.2.1 starts anyway; clients will reject the handshake.')
    elif server['days_left'] <= warn_days:
        findings.append(f'server certificate expires in {server["days_left"]} days; renew before the next restart window.')
    return {'checked_at': now.isoformat(), 'ca_certificates': cas, 'server_certificate': server,
            'valkey_9_2_0_would_abort': aborts_920, 'findings': findings}


def _name(cn: str) -> x509.Name:
    return x509.Name([x509.NameAttribute(NameOID.ORGANIZATION_NAME, "Belgavi's Book Store (synthetic)"),
                      x509.NameAttribute(NameOID.COMMON_NAME, cn)])


def _cert(subject: str, issuer: str, key, issuer_key, start: dt.datetime, end: dt.datetime, ca: bool) -> x509.Certificate:
    b = (x509.CertificateBuilder().subject_name(_name(subject)).issuer_name(_name(issuer))
         .public_key(key.public_key()).serial_number(x509.random_serial_number())
         .not_valid_before(start).not_valid_after(end)
         .add_extension(x509.BasicConstraints(ca=ca, path_length=None), critical=True))
    if not ca:
        b = b.add_extension(x509.SubjectAlternativeName([x509.DNSName('cache.bookstore.test')]), critical=False)
    return b.sign(issuer_key, hashes.SHA256())


def make_fixtures(out: Path, now: dt.datetime) -> None:
    out.mkdir(parents=True, exist_ok=True)
    old_key, new_key, srv_key = (ec.generate_private_key(ec.SECP256R1()) for _ in range(3))
    day = dt.timedelta(days=1)
    old_root = _cert('Bookstore Root 2023', 'Bookstore Root 2023', old_key, old_key, now - 1100 * day, now - 30 * day, True)
    new_root = _cert('Bookstore Root 2026', 'Bookstore Root 2026', new_key, new_key, now - 200 * day, now + 3000 * day, True)
    server = _cert('cache.bookstore.test', 'Bookstore Root 2026', srv_key, new_key, now - 60 * day, now + 14 * day, False)
    pem = lambda c: c.public_bytes(serialization.Encoding.PEM)
    (out / 'ca-bundle.pem').write_bytes(pem(old_root) + pem(new_root))
    (out / 'ca-current-only.pem').write_bytes(pem(new_root))
    (out / 'server.pem').write_bytes(pem(server))


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--make-fixtures')
    ap.add_argument('--ca')
    ap.add_argument('--cert')
    ap.add_argument('--warn-days', type=int, default=21)
    a = ap.parse_args(argv)
    now = dt.datetime.now(UTC)
    if a.make_fixtures:
        make_fixtures(Path(a.make_fixtures), now)
        print('wrote synthetic fixtures to', a.make_fixtures)
        return 0
    if not (a.ca and a.cert):
        ap.error('give --ca and --cert, or --make-fixtures DIR')
    r = audit(Path(a.ca).read_bytes(), Path(a.cert).read_bytes(), now, a.warn_days)
    print(json.dumps(r, indent=2))
    return 1 if r['findings'] else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
