"""Expected outcomes for this example. Author: Sandeep Belgavi."""
import json
import unittest

import example
from ids import STRICT_ID, qualify


class ResponseScopedIds(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = example.main()

    def test_matches_recorded_output(self):
        with open('expected.json', encoding='utf-8') as f:
            self.assertEqual(json.loads(json.dumps(self.r)), json.load(f))

    def test_cache_by_call_id_skips_the_refund(self):
        n = self.r['naive_cache_by_call_id']
        self.assertEqual(n['tools_executed'], ['lookup_order', 'lookup_order'])
        self.assertEqual(n['refunds_issued'], 0)
        self.assertEqual(n['result_returned_for_issue_refund']['status'], 'delivered')
        self.assertIn(('lookup_order', 'issue_refund'), [tuple(p) for p in n['pairing_by_id']])

    def test_scoped_cache_runs_every_call_once(self):
        s = self.r['scoped_by_response']
        self.assertEqual((s['tools_executed'], s['refunds_issued']), (['lookup_order', 'issue_refund', 'lookup_order'], 1))

    def test_colon_form_is_unique_but_rejected(self):
        c = self.r['ids_for_another_provider']
        self.assertEqual((c['colon_form']['unique'], c['colon_form']['accepted_by_strict_pattern']), (True, False))
        self.assertEqual((c['suffix_form']['unique'], c['suffix_form']['accepted_by_strict_pattern']), (True, True))
        self.assertFalse(c['raw_ids']['unique'])

    def test_suffix_matches_the_recorded_library_output(self):
        # recorded_pydantic_ai_2.69.0.txt: qualify_tool_call_id('call_0', 'resp_7f3a') == 'call_0_gf8BbhGy'
        self.assertEqual(qualify('resp_7f3a', 'call_0'), 'call_0_gf8BbhGy')
        self.assertTrue(STRICT_ID.match(qualify('resp_9c41', 'call_1')))


if __name__ == '__main__':
    unittest.main()
