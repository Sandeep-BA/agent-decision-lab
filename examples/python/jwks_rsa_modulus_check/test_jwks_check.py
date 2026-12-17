"""Expected-outcome tests. Author: Sandeep Belgavi. Run: python -m unittest -v

Keys are generated at run time; no key material is stored in the repository.
"""
import base64
import datetime
import unittest

import jwks_check as c
import make_sample as s


class Modulus(unittest.TestCase):
    def test_boundary(self):
        self.assertFalse(c.check_jwks({'keys': [s.jwk('a', 4096)]})[0]['over_limit'])
        self.assertTrue(c.check_jwks({'keys': [s.jwk('a', 4097)]})[0]['over_limit'])

    def test_rotation_set_reports_one_over(self):
        rep = c.check_jwks({'keys': [s.jwk('old', 2048), s.jwk('new', 8192)]})
        self.assertEqual([r['kid'] for r in rep if r['over_limit']], ['new'])

    def test_leading_zero_byte_does_not_inflate(self):
        n = s.synthetic_n(2048, leading_zero=True)
        self.assertEqual(len(base64.urlsafe_b64decode(n + '==')) * 8, 2056)
        self.assertEqual(c.modulus_bits(n), 2048)

    def test_sample_file_summary(self):
        rep = c.check_jwks(s.sample())
        self.assertEqual(sorted(r['kid'] for r in rep if r['over_limit']),
                         ['bookstore-2026', 'bookstore-boundary-4097'])
        self.assertEqual(len(rep), 6)


class X5c(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from cryptography.hazmat.primitives.asymmetric import rsa
        cls.rsa = rsa
        cls.signer = rsa.generate_private_key(public_exponent=65537, key_size=2048)

    def cert_for(self, bits):
        from cryptography import x509
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.x509.oid import NameOID
        n = (1 << (bits - 1)) | 1
        subject_key = self.rsa.RSAPublicNumbers(65537, n).public_key()
        name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, 'bookstore test issuer')])
        now = datetime.datetime(2026, 12, 17, tzinfo=datetime.timezone.utc)
        cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name)
                .public_key(subject_key).serial_number(1)
                .not_valid_before(now).not_valid_after(now + datetime.timedelta(days=1))
                .sign(self.signer, hashes.SHA256()))
        return base64.b64encode(cert.public_bytes(serialization.Encoding.DER)).decode()

    def test_x5c_over_limit_flags_key(self):
        key = s.jwk('small-n-big-cert', 2048)
        key['x5c'] = [self.cert_for(8192)]
        row = c.check_jwks({'keys': [key]})[0]
        self.assertEqual(row['x5c_bits'], [8192])
        self.assertTrue(row['over_limit'])

    def test_x5c_within_limit(self):
        key = s.jwk('ok', 4096)
        key['x5c'] = [self.cert_for(4096)]
        self.assertFalse(c.check_jwks({'keys': [key]})[0]['over_limit'])


if __name__ == '__main__':
    unittest.main()
