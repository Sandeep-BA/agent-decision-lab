"""Author: Sandeep Belgavi. Tests for the OPA v1.23.0 bundle-root pre-upgrade check."""
import json
import unittest
from pathlib import Path

from example import check, data_path

CASES = json.loads(Path(__file__).with_name('cases.json').read_text(encoding='utf-8'))


def run(name):
    c = CASES[name]
    return check(c['files'], c['mode'], c.get('signed'))


class BundleRootTest(unittest.TestCase):
    def test_release_notes_tarball_is_rejected(self):
        r = run('release_notes_tarball')
        self.assertFalse(r['ok'])
        self.assertEqual(r['data']['bundle/data.json'], {'before': 'data.bundle', 'v1_23': 'rejected'})

    def test_opa_build_layout_is_unchanged(self):
        self.assertTrue(run('rebuilt_with_opa_build')['ok'])

    def test_nested_manifest_moves_root_and_drops_files_above(self):
        r = run('nested_manifest_directory')
        self.assertEqual(r['root'], 'policies')
        self.assertEqual(r['left_out'], ['shared/helpers.rego', 'data.json'])
        self.assertEqual(r['data']['policies/orders/data.json']['v1_23'], 'data.orders')

    def test_second_manifest_is_an_error(self):
        self.assertIn('more than one directory', run('fixture_manifest_in_tests')['errors'][0])

    def test_old_signature_names_need_resigning(self):
        self.assertEqual(len(run('old_signature_names')['signature_problems']), 2)

    def test_remote_bundles_warn_today(self):
        r = run('remote_bundle_nested')
        self.assertTrue(r['ok'])
        self.assertIn('future release', r['findings'][0])

    def test_lookalike_manifest_and_dot_slash_paths(self):
        self.assertIn('no longer treated', run('lookalike_manifest')['findings'][0])
        r = check(['./.manifest', './authz.rego'], 'tarball')
        self.assertEqual((r['root'], r['ok']), ('', True))
        self.assertEqual(check(['./x/.manifest'], 'tarball')['root'], 'x')

    def test_data_path_mapping(self):
        self.assertEqual(data_path('data.json'), 'data')
        self.assertEqual(data_path('a/b/data.json'), 'data.a.b')

    def test_bad_mode(self):
        with self.assertRaises(ValueError):
            check([], 'zip')

    def test_expected_json(self):
        expected = json.loads(Path(__file__).with_name('expected.json').read_text(encoding='utf-8'))
        for name in CASES:
            self.assertEqual(run(name), expected[name], name)


if __name__ == '__main__':
    unittest.main()
