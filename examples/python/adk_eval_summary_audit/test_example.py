"""Expected findings for the eval summary audit. Author: Sandeep Belgavi."""
import copy
import json
import unittest

import audit

FIXTURE = 'fixtures/helpdesk.evalset_result.json'


class AuditTest(unittest.TestCase):
    def setUp(self):
        self.data = audit.load(FIXTURE)
        self.report = audit.audit(self.data)
        self.kinds = {(f['eval_id'], f['kind']) for f in self.report['findings']}

    def test_matches_expected_json(self):
        with open('expected.json', encoding='utf-8') as f:
            self.assertEqual(self.report, json.load(f))

    def test_correct_summary_is_quiet(self):
        self.assertFalse([f for f in self.report['findings'] if f['eval_id'] == 'refund_policy'])

    def test_undecided_run_is_not_a_pass(self):
        r = self.report['recomputed']['return_window']
        self.assertEqual((r['passed_runs'], r['not_evaluated_runs'], r['pass_rate']), (3, 1, 0.75))
        self.assertIn(('return_window', 'count_mismatch'), self.kinds)

    def test_combined_files_are_detected(self):
        self.assertIn(('gift_card', 'duplicate_repetition_index'), self.kinds)
        self.assertEqual(self.report['recomputed']['gift_card']['num_runs'], 7)

    def test_crash_allowance(self):
        self.assertIn(('order_status', 'crash_allowance'), self.kinds)
        r = self.report['recomputed']['order_status']
        self.assertEqual((r['crashed_runs'], r['pass_rate']), (2, 1.0))

    def test_missing_index_and_summary(self):
        self.assertIn(('address_change', 'missing_repetition_index'), self.kinds)
        self.assertIn(('address_change', 'missing_summary'), self.kinds)

    def test_run_status_rules(self):
        self.assertEqual(audit.run_status({'final_eval_status': 2, 'overall_eval_metric_results': [], 'eval_metric_result_per_invocation': []}), 'crashed')
        self.assertEqual(audit.run_status({'final_eval_status': 2, 'overall_eval_metric_results': [{'eval_status': 2}]}), 'failed')
        self.assertEqual(audit.run_status({'final_eval_status': 1, 'overall_eval_metric_results': [{'eval_status': 1}, {'eval_status': 3}]}), 'undecided')
        self.assertEqual(audit.run_status({'final_eval_status': 3, 'overall_eval_metric_results': [{'eval_status': 4}]}), 'undecided')
        self.assertIsNone(audit.recompute([{'final_eval_status': 2, 'overall_eval_metric_results': []}])['pass_rate'])

    def test_camel_case_and_double_encoded_files_load_the_same(self):
        import os
        import tempfile
        camel = json.loads(json.dumps(self.data).replace('"eval_case_results"', '"evalCaseResults"').replace('"repetition_index"', '"repetitionIndex"'))
        with tempfile.TemporaryDirectory() as d:
            for name, payload in (('camel.json', json.dumps(camel)), ('double.json', json.dumps(json.dumps(self.data)))):
                p = os.path.join(d, name)
                with open(p, 'w', encoding='utf-8') as f:
                    f.write(payload)
                self.assertEqual(audit.audit(audit.load(p)), self.report, name)

    def test_fixed_file_passes(self):
        d = copy.deepcopy(self.data)
        d['eval_case_results'] = [r for r in d['eval_case_results'] if r['eval_id'] == 'refund_policy']
        d['multi_run_case_summaries'] = d['multi_run_case_summaries'][:1]
        self.assertEqual(audit.audit(d)['findings'], [])
        d['multi_run_case_summaries'].append(dict(d['multi_run_case_summaries'][0], eval_id='ghost'))
        self.assertEqual([f['kind'] for f in audit.audit(d)['findings']], ['orphan_summary'])


if __name__ == '__main__':
    unittest.main()
