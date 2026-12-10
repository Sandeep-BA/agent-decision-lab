"""Tests build throwaway certificates at run time; no key material is stored. Author: Sandeep Belgavi."""
import datetime as dt
import ipaddress
import tempfile
import unittest
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID

from find_cn_only_certs import scan


def make(cn, sans=None, ca=False):
    key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, cn)])
    now = dt.datetime.now(dt.timezone.utc)
    b = (x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key())
         .serial_number(x509.random_serial_number()).not_valid_before(now).not_valid_after(now + dt.timedelta(days=1))
         .add_extension(x509.BasicConstraints(ca=ca, path_length=None), critical=True))
    if sans:
        b = b.add_extension(x509.SubjectAlternativeName(sans), critical=False)
    return b.sign(key, hashes.SHA256()).public_bytes(serialization.Encoding.PEM)


class ScanTests(unittest.TestCase):
    def test_statuses(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, "cn_only.pem").write_bytes(make("books.test"))
            Path(d, "san.pem").write_bytes(make("books.test", [x509.DNSName("books.test")]))
            Path(d, "ip.pem").write_bytes(make("10.0.0.5", [x509.IPAddress(ipaddress.ip_address("10.0.0.5"))]))
            Path(d, "ca.pem").write_bytes(make("Store Test CA", ca=True))
            got = {Path(r["file"]).name: r["status"] for r in scan([d])}
        self.assertEqual(got, {"cn_only.pem": "cn_only", "san.pem": "ok", "ip.pem": "ok", "ca.pem": "ca"})

    def test_bundle_with_two_certificates(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, "chain.pem").write_bytes(make("books.test") + make("Store Test CA", ca=True))
            rows = scan([str(Path(d, "chain.pem"))])
        self.assertEqual([r["status"] for r in rows], ["cn_only", "ca"])
        self.assertEqual(rows[0]["subject_cn"], ["books.test"])


if __name__ == "__main__":
    unittest.main()
