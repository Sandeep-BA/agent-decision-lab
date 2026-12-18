"""Tests for discovery_probe.py (needs git on PATH). Author: Sandeep Belgavi."""
import shutil
import unittest

import discovery_probe as dp


@unittest.skipUnless(shutil.which('git'), 'git not on PATH')
class DiscoveryProbeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = {(r['state'], r['policy']): r for r in dp.run()}

    def test_healthy_clone_uses_dot_git_under_both_policies(self):
        for p in ('all', 'explicit'):
            r = self.rows[('healthy_clone', p)]
            self.assertEqual(r['git_dir'], '.git')
            self.assertFalse(r['embedded_config_read'])

    def test_damaged_head_makes_worktree_the_repository_with_all(self):
        r = self.rows[('damaged_head', 'all')]
        self.assertTrue(r['is_worktree_root'])
        self.assertTrue(r['embedded_config_read'])

    def test_explicit_refuses_the_implicit_bare_repository(self):
        r = self.rows[('damaged_head', 'explicit')]
        self.assertIsNone(r['git_dir'])
        self.assertFalse(r['embedded_config_read'])
        self.assertIn("safe.bareRepository is 'explicit'", r['error'])


if __name__ == '__main__':
    unittest.main()
