"""Expected-outcome tests. Author: Sandeep Belgavi.

Run: python -m unittest -v
Set OPA_BIN to an opa executable to also run the live comparison.
"""
import json
import os
import unittest

import compare
import index_model as m

HERE = os.path.dirname(os.path.abspath(__file__))


def load(version):
    with open(os.path.join(HERE, f'recorded_{version}.json'), encoding='utf-8') as f:
        return json.load(f)


class Model(unittest.TestCase):
    def test_backslash_before_delimiter_bypasses_old_index(self):
        r = m.decide('*.exe', 'setup\\.exe', ['.'], '1.23.2')
        self.assertTrue(r['builtin'])
        self.assertTrue(r['bypass'])
        self.assertTrue(m.decide('*.exe', 'setup\\.exe', ['.'], '1.23.3')['deny'])

    def test_backslash_elsewhere_is_harmless(self):
        self.assertTrue(m.decide('*.exe', 'a\\b.exe', ['.'], '1.23.2')['deny'])

    def test_literal_segment_is_not_a_bypass(self):
        r = m.decide('bin.*.sh', 'bin\\.tool.sh', ['.'], '1.23.2')
        self.assertFalse(r['builtin'])
        self.assertFalse(r['bypass'])

    def test_custom_delimiter(self):
        self.assertTrue(m.decide('etc:*:conf', 'etc:x\\:conf', [':'], '1.23.2')['bypass'])
        self.assertTrue(m.decide('etc:*:conf', 'etc:x\\:conf', [':'], '1.23.3')['deny'])

    def test_empty_list_means_default_dot(self):
        self.assertFalse(m.decide('*.exe', 'a.b.exe', [], '1.23.3')['builtin'])


class Harness(unittest.TestCase):
    def test_variants(self):
        self.assertEqual(compare.hostile_variants('a.b:c', ['.', ':']), ['a.b:c', 'a\\.b:c', 'a.b\\:c'])

    def test_recorded_old_version_has_three_disagreements(self):
        rec = load('1.23.2')['policies']
        values = sorted(d['value'] for p in rec.values() for d in p['disagreements'])
        self.assertEqual(values, ['bin.tool\\.sh', 'etc:x\\:conf', 'setup\\.exe'])
        self.assertEqual(rec['glob_safe.rego']['disagreements'], [])

    def test_recorded_fixed_version_has_none(self):
        rec = load('1.23.3')['policies']
        self.assertEqual(sum(len(p['disagreements']) for p in rec.values()), 0)

    def test_model_agrees_with_recorded_binaries(self):
        found = {d['value'] for p in load('1.23.2')['policies'].values() for d in p['disagreements']}
        for policy, field, values, delims in compare.CASES:
            if policy == 'glob_safe.rego':
                continue
            for base in values:
                for v in compare.hostile_variants(base, delims):
                    pats = {'glob.rego': [('*.exe', ['.'])],
                            'glob_multi.rego': [('bin.*.sh', ['.']), ('etc:*:conf', [':'])]}[policy]
                    bypass = any(m.decide(p, v, d, '1.23.2')['bypass'] for p, d in pats)
                    self.assertEqual(bypass, v in found, v)

    @unittest.skipUnless(os.environ.get('OPA_BIN'), 'set OPA_BIN to run against a real binary')
    def test_live(self):
        opa = os.environ['OPA_BIN']
        report = compare.check(opa)
        total = sum(len(p['disagreements']) for p in report.values())
        expected = 3 if compare.version(opa) == '1.23.2' else 0
        self.assertEqual(total, expected)


if __name__ == '__main__':
    unittest.main()
