"""Tests for audit.py. Author: Sandeep Belgavi. Run: python -m unittest -v"""
import unittest

from audit import audit, hba_methods, main

BASE = """[databases]
shop = host=10.0.2.40 dbname=shop
[pgbouncer]
"""


def hits(version, extra='', hba=None, auth_file=None):
    return {r['cve'][-6:] for r in audit(version, BASE + extra, hba, auth_file) if r['applies']}


class Fixtures(unittest.TestCase):
    def test_the_four_synthetic_deployments(self):
        r = main([])
        self.assertEqual(r['desk_session'], ['CVE-2026-145684', 'CVE-2026-145685'])
        self.assertEqual(len(r['orders_transaction']), 7)
        self.assertIn('CVE-2026-145679', r['reports_hba'])
        self.assertEqual(r['upgraded'], [])


class Rules(unittest.TestCase):
    def test_version_ranges(self):
        self.assertIn('145678', hits('1.6.0', 'auth_user = a\n'))
        self.assertNotIn('145678', hits('1.5.9', 'auth_user = a\n'))
        self.assertNotIn('145687', hits('1.22.1'))
        self.assertIn('145687', hits('1.23.0'))
        self.assertNotIn('145687', hits('1.26.1', 'log_connections = 0\n'))
        self.assertNotIn('145681', hits('1.20.1', 'max_prepared_statements = 50\n'))

    def test_pool_mode_per_database(self):
        text = '[databases]\nshop = host=10.0.2.40 pool_mode=transaction\n[pgbouncer]\n'
        self.assertIn('CVE-2026-145683', {r['cve'] for r in audit('1.26.1', text) if r['applies']})
        self.assertNotIn('145683', hits('1.26.1'))

    def test_auth_query_methods(self):
        self.assertIn('145682', hits('1.26.1', 'auth_type = plain\nauth_user = a\n'))
        self.assertNotIn('145682', hits('1.26.1', 'auth_type = scram-sha-256\nauth_user = a\n'))

    def test_scram_empty_password(self):
        self.assertIn('145680', hits('1.26.1', 'auth_type = scram-sha-256\n', auth_file='"reports_ro" ""'))
        self.assertNotIn('145680', hits('1.26.1', 'auth_type = scram-sha-256\n', auth_file='"desk" "x"'))

    def test_hba_ldap_and_clear_text(self):
        hba = 'host all all 10.0.0.0/8 ldap ldapurl="ldap://x"\nlocal all all peer\n'
        self.assertEqual(hba_methods(hba), {'ldap', 'peer'})
        self.assertIn('145679', hits('1.25.0', 'auth_type = hba\n', hba=hba))
        self.assertNotIn('145679', hits('1.24.1', 'auth_type = hba\n', hba=hba))
        self.assertIn('145686', hits('1.26.1', 'auth_type = plain\n'))

    def test_prepared_statements_default(self):
        self.assertIn('145681', hits('1.26.0'))
        self.assertNotIn('145681', hits('1.26.0', 'max_prepared_statements = 0\n'))

    def test_fixed_version(self):
        self.assertEqual(audit('1.26.2', BASE)[0]['cve'], 'none')


if __name__ == '__main__':
    unittest.main()
