"""Tests for the field-ownership model. Author: Sandeep Belgavi."""
import json, subprocess, sys, unittest
from pathlib import Path
from ownership import LiveObject, Conflict, lint_replicas

HERE = Path(__file__).resolve().parent


class OwnershipTests(unittest.TestCase):
    def test_example_output_matches_expected(self):
        out = subprocess.run([sys.executable, 'example.py'], cwd=HERE, capture_output=True, text=True, check=True).stdout
        self.assertEqual(json.loads(out), json.loads((HERE / 'expected.json').read_text(encoding='utf-8')))

    def test_client_side_apply_resets_the_autoscaler(self):
        o = LiveObject(); o.client_side_apply('k', {'spec.replicas': 3}); o.update('hpa', {'spec.replicas': 7})
        o.client_side_apply('k', {'spec.replicas': 3})
        self.assertEqual(o.values['spec.replicas'], 3)

    def test_server_side_apply_conflicts_and_leaves_the_value(self):
        o = LiveObject(); o.server_side_apply('ci', {'spec.replicas': 3}); o.update('hpa', {'spec.replicas': 7})
        with self.assertRaises(Conflict):
            o.server_side_apply('ci', {'spec.replicas': 3})
        self.assertEqual((o.values['spec.replicas'], o.owners_of('spec.replicas')), (7, ['hpa']))

    def test_force_takes_ownership(self):
        o = LiveObject(); o.server_side_apply('ci', {'spec.replicas': 3}); o.update('hpa', {'spec.replicas': 7})
        o.server_side_apply('ci', {'spec.replicas': 3}, force=True)
        self.assertEqual(o.owners_of('spec.replicas'), ['ci'])

    def test_same_value_shares_and_omitting_releases(self):
        o = LiveObject(); o.server_side_apply('a', {'x': 1}); o.server_side_apply('b', {'x': 1})
        self.assertEqual(o.owners_of('x'), ['a', 'b'])
        o.server_side_apply('a', {})
        self.assertEqual((o.values['x'], o.owners_of('x')), (1, ['b']))

    def test_sole_owner_omitting_a_defaulted_field_resets_it(self):
        o = LiveObject(); o.server_side_apply('ci', {'spec.replicas': 5}); o.server_side_apply('ci', {})
        self.assertEqual(o.values['spec.replicas'], 1)

    def test_shared_value_change_is_a_conflict(self):
        o = LiveObject(); o.server_side_apply('a', {'x': 1}); o.server_side_apply('b', {'x': 1})
        with self.assertRaises(Conflict):
            o.server_side_apply('a', {'x': 2})

    def test_lint(self):
        d = {'kind': 'Deployment', 'metadata': {'name': 'web'}, 'spec': {'replicas': 2}}
        h = {'kind': 'HorizontalPodAutoscaler', 'metadata': {'name': 'web'}, 'spec': {'scaleTargetRef': {'kind': 'Deployment', 'name': 'web'}}}
        self.assertEqual(len(lint_replicas([d, h])), 1)
        self.assertEqual(lint_replicas([d]), [])


if __name__ == '__main__':
    unittest.main()
