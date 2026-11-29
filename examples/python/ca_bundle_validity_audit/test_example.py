"""Author: Sandeep Belgavi. Tests for the CA bundle validity audit, on freshly generated synthetic certificates."""
import datetime as dt
import tempfile
import unittest
from pathlib import Path

from example import UTC, audit, load_pem_bundle, make_fixtures

NOW = dt.datetime(2026, 11, 29, 12, 0, tzinfo=UTC)


class CaBundleAuditTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.dir = Path(cls.tmp.name)
        make_fixtures(cls.dir, NOW)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def read(self, name):
        return (self.dir / name).read_bytes()

    def test_bundle_with_retired_root_would_abort_9_2_0(self):
        r = audit(self.read('ca-bundle.pem'), self.read('server.pem'), NOW)
        self.assertTrue(r['valkey_9_2_0_would_abort'])
        self.assertEqual([c['state'] for c in r['ca_certificates']], ['expired', 'valid'])
        self.assertIn('Remove it from the bundle', r['findings'][0])

    def test_clean_bundle_still_warns_about_server_expiry(self):
        r = audit(self.read('ca-current-only.pem'), self.read('server.pem'), NOW)
        self.assertFalse(r['valkey_9_2_0_would_abort'])
        self.assertEqual(len(r['findings']), 1)
        self.assertIn('expires in 14 days', r['findings'][0])

    def test_expired_server_certificate(self):
        later = NOW + dt.timedelta(days=20)
        r = audit(self.read('ca-current-only.pem'), self.read('server.pem'), later)
        self.assertEqual(r['server_certificate']['state'], 'expired')
        self.assertTrue(r['valkey_9_2_0_would_abort'])

    def test_quiet_when_everything_is_valid(self):
        r = audit(self.read('ca-current-only.pem'), self.read('server.pem'), NOW, warn_days=7)
        self.assertEqual(r['findings'], [])

    def test_empty_input_rejected(self):
        with self.assertRaises(ValueError):
            load_pem_bundle(b'')


if __name__ == '__main__':
    unittest.main()
