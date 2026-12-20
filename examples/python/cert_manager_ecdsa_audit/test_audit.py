"""Author: Sandeep Belgavi. Run with: python -m unittest -v"""
import json
import unittest
from pathlib import Path

from audit import audit, denied_by_max_size, findings

ITEMS = {c['metadata']['name']: c for c in json.loads(Path(__file__).with_name('certificates.json').read_text())['items']}


class Audit(unittest.TestCase):
    def test_only_an_unset_ecdsa_size_moves(self):
        moves = [n for n, c in ITEMS.items() if 'becomes P-384' in (findings(c)['curve'] or '')]
        self.assertEqual(moves, ['storefront', 'catalog'])

    def test_rotation_never_keeps_the_old_key(self):
        self.assertIn('keeps its P-256 key', findings(ITEMS['help-desk'])['curve'])

    def test_pinned_size_still_loses_key_encipherment(self):
        found = findings(ITEMS['returns-api'])
        self.assertEqual((found['curve'], found['usages']), (None, 'stops requesting key encipherment'))

    def test_explicit_usages_do_not_change(self):
        self.assertIsNone(findings(ITEMS['catalog'])['usages'])
        self.assertEqual(findings(ITEMS['orders']), {'curve': None, 'usages': None, 'shim': None})

    def test_ed25519_and_rsa(self):
        self.assertIsNotNone(findings(ITEMS['search'])['usages'])
        self.assertEqual([findings(ITEMS[n])['usages'] for n in ('covers', 'reports')], [None, None])

    def test_soonest_renewal_first(self):
        self.assertEqual([r[1] for r in audit(list(ITEMS.values()))],
                         ['shop/catalog', 'shop/help-desk', 'shop/returns-api', 'shop/storefront', 'shop/search'])

    def test_policy_denials(self):
        self.assertEqual([n for n, c in ITEMS.items() if denied_by_max_size(c, 256)], ['storefront', 'catalog'])
        self.assertFalse(any(denied_by_max_size(c, 384) for c in ITEMS.values()))

    def test_owner_gets_the_annotation(self):
        self.assertEqual(findings(ITEMS['catalog'])['shim'], 'set the size annotation on the Ingress')


if __name__ == '__main__':
    unittest.main()
