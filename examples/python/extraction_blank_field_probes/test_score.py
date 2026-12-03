"""Tests for score.py. Author: Sandeep Belgavi."""
import json, unittest
from pathlib import Path
import score

HERE = Path(__file__).resolve().parent


class BlankProbes(unittest.TestCase):
    def setUp(self):
        self.docs = score.make_docs()
        self.orig = [d for d in self.docs if d['kind'] == 'original']

    def test_expected_is_current(self):
        exp = json.loads((HERE / 'expected.json').read_text(encoding='utf-8'))
        self.assertEqual(exp, json.loads(json.dumps({'careful': score.score(self.docs, score.careful), 'eager': score.score(self.docs, score.eager)})))

    def test_probes_change_exactly_one_field(self):
        by_id = {d['id']: d for d in self.docs}
        for d in self.docs:
            if d['kind'] == 'probe':
                base = by_id[d['id'].split('-probe-')[0]]
                diff = [f for f in score.FIELDS if base['gold'][f] != d['gold'][f]]
                self.assertEqual(len(diff), 1)
                self.assertIsNone(d['gold'][diff[0]])

    def test_present_value_accuracy_hides_invention(self):
        e = score.score(self.docs, score.eager)['fields']
        for f in ('quantity', 'return_reason', 'phone'):
            self.assertEqual(e[f]['accuracy_on_present'], 1.0)
            self.assertGreater(e[f]['invented'], 0)
            self.assertFalse(e[f]['accept'])

    def test_without_probes_some_fields_are_never_tested_on_blanks(self):
        e = score.score(self.orig, score.eager)['fields']
        self.assertEqual(e['quantity']['abstained'] + e['quantity']['invented'], 0)
        self.assertFalse(e['quantity']['accept'], 'a field with no blank examples cannot be accepted')

    def test_careful_extractor_passes(self):
        self.assertTrue(all(v['accept'] for v in score.score(self.docs, score.careful)['fields'].values()))


if __name__ == '__main__':
    unittest.main()
