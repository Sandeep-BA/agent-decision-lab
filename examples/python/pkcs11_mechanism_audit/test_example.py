"""Tests for the RSA signing-mechanism audit. Author: Sandeep Belgavi."""
import json, unittest
from pathlib import Path
import audit, example


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.r = {k['label']: audit.audit(k) for k in example.INVENTORY}

    def test_threshold_is_about_half_the_block(self):
        self.assertEqual(audit.threshold_bytes(1024), 65)

    def test_classes(self):
        got = {k: v['class'] for k, v in self.r.items()}
        self.assertEqual(got, {'invoice-signing-2019': 'raw_oracle', 'legacy-token-signer': 'format_no_obstacle',
                               'catalogue-feed-sha512': 'digest_at_threshold', 'order-receipts-sha256': 'digest_affine',
                               'release-signing-2024': 'hash_inside', 'partner-api-2023': 'raw_oracle', 'backup-wrap-key': 'not_signing'})

    def test_no_allowed_list_means_raw_is_possible(self):
        self.assertTrue(any('CKA_ALLOWED_MECHANISMS' in a for a in self.r['invoice-signing-2019']['actions']))

    def test_2048_bit_raw_interface_is_still_flagged(self):
        self.assertTrue(any('hash-inside' in a for a in self.r['partner-api-2023']['actions']))
        self.assertFalse(any('retire' in a for a in self.r['partner-api-2023']['actions']))

    def test_direct_access_overrides_application_digest(self):
        k = dict(example.INVENTORY[3], direct_access=True)
        self.assertEqual(audit.audit(k)['class'], 'format_no_obstacle')

    def test_toy_algebra(self):
        self.assertTrue(audit.toy_raw_oracle_demo()['verifies'])

    def test_matches_expected(self):
        e = json.loads(Path(__file__).with_name('expected.json').read_text(encoding='utf-8'))
        self.assertEqual(json.loads(json.dumps([audit.audit(k) for k in example.INVENTORY])), e['keys'])


if __name__ == '__main__':
    unittest.main()
