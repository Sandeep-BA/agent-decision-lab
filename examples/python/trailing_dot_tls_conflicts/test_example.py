"""Author: Sandeep Belgavi. Expected outcomes of the trailing-dot conflict model (also asserted by the site lab)."""
import json
import unittest
from pathlib import Path

from example import audit, parse, resolve

FIX = json.loads(Path(__file__).with_name('fixtures.json').read_text(encoding='utf-8'))


def run(name, **over):
    f = dict(FIX[name], **over)
    return resolve(parse(f['routers']), f['version'], f['strict'])


class TrailingDotTest(unittest.TestCase):
    def test_before_fix_the_conflict_is_missed(self):
        m = run('before_fix')['metrics']
        self.assertEqual((m['conflictsDetected'], m['hostsWithMixedOptions']), (0, 1))
        self.assertEqual(run('before_fix_strict')['metrics']['routersDisabled'], 0)

    def test_patched_without_strict_downgrades_the_protected_router(self):
        r = run('patched_not_strict')
        self.assertEqual(r['metrics']['protectedDowngraded'], 1)
        self.assertEqual({x['router']: x['effective'] for x in r['rows']}['staff-admin'], 'default')

    def test_patched_strict_disables_both(self):
        r = run('patched_strict')
        self.assertEqual(r['metrics']['routersDisabled'], 2)
        self.assertEqual({x['router']: x['effective'] for x in r['rows']}['shop'], 'default')

    def test_case_was_already_normalized(self):
        self.assertEqual(run('case_only')['metrics']['conflictsDetected'], 2)

    def test_same_options_and_other_entrypoints_are_not_conflicts(self):
        self.assertEqual(run('same_options')['metrics']['conflictsDetected'], 0)
        self.assertEqual(run('other_entrypoint')['metrics']['conflictsDetected'], 0)

    def test_router_without_host_and_custom_options_conflicts(self):
        r = resolve(parse('catch-all websecure - mtls-staff'), '3.7.20', True)
        self.assertEqual(r['metrics']['routersDisabled'], 1)

    def test_audit_flags_dots_and_foreign_hosts(self):
        routers = parse(FIX['before_fix']['routers'])
        found = audit(routers, {'admin.bookstore.test': 'staff', 'shop.bookstore.test': 'shop'})
        self.assertEqual(found, ['tenant-promo: host admin.bookstore.test. ends with a dot',
                                 'tenant-promo: host admin.bookstore.test belongs to staff'])

    def test_invalid_input(self):
        for bad in ('', 'a b c', 'r ep h o\nr ep h2 o'):
            with self.assertRaises(ValueError):
                parse(bad)
        with self.assertRaises(ValueError):
            resolve(parse('r ep h o'), '3.6.0', False)

    def test_expected_json(self):
        expected = json.loads(Path(__file__).with_name('expected.json').read_text(encoding='utf-8'))
        for name in FIX:
            self.assertEqual(run(name)['metrics'], expected[name], name)


if __name__ == '__main__':
    unittest.main()
