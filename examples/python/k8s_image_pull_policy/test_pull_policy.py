"""Tests for pull_policy.py. Author: Sandeep Belgavi.

The defaulting cases follow the four rules on kubernetes.io/docs/concepts/containers/images (Default image pull policy)
and the v1.35.9 source, including the one case where they read differently: a reference with both :latest and a digest.
"""
import unittest

from pull_policy import NODES, REG, default_policy, parse_image, simulate

IMG = 'shop.example/bookstore-api:2.4'


class PullPolicyTests(unittest.TestCase):
    def test_documented_defaults(self):
        self.assertEqual(default_policy('bookstore-api@sha256:bbbb'), 'IfNotPresent')  # digest
        self.assertEqual(default_policy('bookstore-api:latest'), 'Always')            # :latest
        self.assertEqual(default_policy('bookstore-api'), 'Always')                   # no tag
        self.assertEqual(default_policy('bookstore-api:2.4'), 'IfNotPresent')         # other tag

    def test_latest_plus_digest_follows_the_source(self):
        # defaults.go checks tag == "latest"; ParseImageName keeps the tag when a digest is also present.
        self.assertEqual(default_policy('bookstore-api:latest@sha256:bbbb'), 'Always')

    def test_registry_port_is_not_a_tag(self):
        self.assertEqual(parse_image('localhost:5000/bookstore-api'), ('localhost:5000/bookstore-api', 'latest', ''))

    def test_explicit_policy_wins_and_is_validated(self):
        self.assertEqual(default_policy('bookstore-api', 'IfNotPresent'), 'IfNotPresent')
        with self.assertRaises(ValueError):
            default_policy('bookstore-api', 'Sometimes')

    def test_repushed_tag_with_ifnotpresent_runs_two_versions(self):
        runs = {n: r['runs'] for n, r in simulate(IMG, default_policy(IMG), REG, NODES).items()}
        self.assertEqual(runs, {'node-a': 'sha256:aaaa', 'node-b': 'sha256:aaaa', 'node-c': 'sha256:bbbb'})

    def test_always_and_digest_converge(self):
        for img, pol in ((IMG, 'Always'), ('shop.example/bookstore-api@sha256:bbbb', '')):
            runs = {r['runs'] for r in simulate(img, default_policy(img, pol), REG, NODES).values()}
            self.assertEqual(runs, {'sha256:bbbb'}, img)

    def test_never_fails_on_an_empty_node(self):
        self.assertEqual(simulate(IMG, 'Never', REG, NODES)['node-c']['error'], 'ErrImageNeverPull')


if __name__ == '__main__':
    unittest.main()
