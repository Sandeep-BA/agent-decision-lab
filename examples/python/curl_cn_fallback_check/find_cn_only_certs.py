"""Find server certificates that name a host only in the subject Common Name.

Author: Sandeep Belgavi. From curl 8.24.0, curl built with OpenSSL or a fork (LibreSSL, BoringSSL, AWS-LC)
no longer falls back to the CN when a certificate has no subjectAltName, so such certificates stop
verifying. This scans PEM files (one or more certificates each) and reports, per certificate, whether it
has DNS or IP subjectAltName entries and which names a CN-only match would have used.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from cryptography import x509
from cryptography.x509.oid import ExtensionOID, NameOID


def inspect(cert: x509.Certificate) -> dict:
    cn = [a.value for a in cert.subject.get_attributes_for_oid(NameOID.COMMON_NAME)]
    try:
        san = cert.extensions.get_extension_for_oid(ExtensionOID.SUBJECT_ALTERNATIVE_NAME).value
        names = [str(n) for n in san.get_values_for_type(x509.DNSName)] + \
                [str(n) for n in san.get_values_for_type(x509.IPAddress)]
    except x509.ExtensionNotFound:
        names = []
    try:
        is_ca = cert.extensions.get_extension_for_oid(ExtensionOID.BASIC_CONSTRAINTS).value.ca
    except x509.ExtensionNotFound:
        is_ca = False
    status = "ca" if is_ca else ("ok" if names else ("cn_only" if cn else "no_names"))
    return {"subject_cn": cn, "san_names": names, "status": status,
            "not_after": cert.not_valid_after_utc.isoformat()}


def scan(paths: list[str]) -> list[dict]:
    rows = []
    for p in paths:
        files = sorted(Path(p).rglob("*.pem")) + sorted(Path(p).rglob("*.crt")) if Path(p).is_dir() else [Path(p)]
        for f in files:
            for i, cert in enumerate(x509.load_pem_x509_certificates(f.read_bytes())):
                rows.append({"file": str(f), "index": i, **inspect(cert)})
    return rows


if __name__ == "__main__":
    result = scan(sys.argv[1:] or ["."])
    print(json.dumps(result, indent=2))
    sys.exit(1 if any(r["status"] in ("cn_only", "no_names") for r in result) else 0)
