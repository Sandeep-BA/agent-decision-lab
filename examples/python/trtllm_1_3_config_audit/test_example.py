"""Expected outcomes for this example. Author: Sandeep Belgavi."""
import json
import unittest

import example
from audit import audit, effective


class TrtLlm13Audit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = example.main()

    def test_matches_recorded_output(self):
        with open('expected.json', encoding='utf-8') as f:
            self.assertEqual(json.loads(json.dumps(self.r)), json.load(f))

    def test_explicit_flag_changes_the_effective_batch_size(self):
        b = self.r['before_upgrade']
        self.assertEqual((b['effective_under_1_2']['max_batch_size'], b['effective_under_1_3']['max_batch_size']), (16, 64))

    def test_unset_flags_still_fall_back_to_yaml(self):
        self.assertEqual(effective({}, {'max_seq_len': 4096}, (1, 3)), {'max_seq_len': 4096})

    def test_before_upgrade_findings(self):
        ids = [f['id'] for f in self.r['before_upgrade']['findings']]
        self.assertEqual(ids, ['auth-key-mixed', 'chat-template-opt-in', 'cli-over-yaml', 'kv-timeout-default',
                               'logprobs-cap', 'perf-metrics-removed', 'telemetry-on'])
        self.assertEqual(self.r['before_upgrade']['blocking'], 5)

    def test_after_fixes_is_clean(self):
        self.assertEqual((self.r['after_fixes']['findings'], self.r['after_fixes']['blocking']), ([], 0))

    def test_any_documented_opt_out_counts(self):
        base = json.load(open('fixtures/after_fixes.json', encoding='utf-8'))
        for env in ({'DO_NOT_TRACK': '1'}, {'TELEMETRY_DISABLED': 'true'}):
            self.assertEqual(audit(dict(base, env=env))['findings'], [])
        self.assertEqual([f['id'] for f in audit(dict(base, env={'DO_NOT_TRACK': '0'}))['findings']], ['telemetry-on'])

    def test_all_unkeyed_is_only_a_deprecation(self):
        base = json.load(open('fixtures/after_fixes.json', encoding='utf-8'))
        base['disaggregated']['workers'] = [dict(w, auth_key_set=False) for w in base['disaggregated']['workers']]
        self.assertEqual([(f['id'], f['severity']) for f in audit(base)['findings']], [('auth-key-missing', 'low')])


if __name__ == '__main__':
    unittest.main()
