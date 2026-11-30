"""Tests for permission-bound skill discovery. Author: Sandeep Belgavi."""
import unittest
from pathlib import Path
import example as ex


class DiscoveryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = ex.scenario()

    def test_unrestricted_walk_ignores_grants(self):
        self.assertTrue(self.r['unrestricted'][3]['leaks_denied_skill'])
        self.assertEqual(self.r['unrestricted'][3]['source'], 'walk')

    def test_restricted_walk_but_stale_cache_leaks(self):
        rows = self.r['restricted']
        self.assertTrue(rows[1]['leaks_denied_skill'])
        self.assertEqual(rows[1]['source'], 'cache')
        self.assertFalse(rows[3]['leaks_denied_skill'])

    def test_access_keyed_never_leaks_and_reuses_when_access_returns(self):
        rows = self.r['access_keyed']
        self.assertFalse(any(x['leaks_denied_skill'] for x in rows))
        self.assertEqual([x['source'] for x in rows], ['walk', 'walk', 'cache', 'walk'])
        self.assertEqual(rows[1]['skills'], ['order-lookup', 'refund-letter'])

    def test_accessor_blocks_prefix_tricks(self):
        base = ex.workspace()
        fs = ex.Accessor([base / 'project'])
        (base / 'project-evil').mkdir()
        with self.assertRaises(PermissionError):
            fs.listdir(base / 'project-evil')
        with self.assertRaises(PermissionError):
            fs.listdir(base / 'project' / '..' / 'downloads')

    def test_cache_key_changes_with_grants(self):
        base = Path('/tmp/x')
        self.assertNotEqual(ex.Accessor([base / 'a']).cache_key(), ex.Accessor([base / 'a', base / 'b']).cache_key())
        self.assertEqual(ex.Accessor([base / 'b', base / 'a']).cache_key(), ex.Accessor([base / 'a', base / 'b']).cache_key())


if __name__ == '__main__':
    unittest.main()
