"""Expected outcomes for the intent version example. Author: Sandeep Belgavi."""
import json
import unittest

import example
from intents import VersionedReceiver, fingerprint


class IntentVersionTest(unittest.TestCase):
    def setUp(self):
        self.result = example.main()

    def test_matches_recorded_output(self):
        with open('expected.json', encoding='utf-8') as f:
            self.assertEqual(json.loads(json.dumps(self.result)), json.load(f))

    def test_request_key_pays_duplicates(self):
        s = self.result['request_key']['score']
        self.assertEqual((s['refunds_paid'], s['duplicate_refunds'], s['intents_correct']), (6, 4, 0))

    def test_intent_key_pays_the_stale_amount(self):
        s = self.result['intent_key']['score']
        self.assertEqual((s['refunds_paid'], s['stale_amount_paid'], s['intents_correct']), (2, 1, 1))
        paid = {e['intent_id']: e['amount'] for e in self.result['intent_key']['effects']}
        self.assertEqual(paid['refund:BB-1201'], 30.0)

    def test_versioned_pays_each_final_plan_once(self):
        s = self.result['versioned']['score']
        self.assertEqual((s['refunds_paid'], s['duplicate_refunds'], s['stale_amount_paid'], s['intents_correct']), (2, 0, 0, 2))
        outcomes = [t.get('outcome') for t in self.result['versioned']['trace']]
        self.assertEqual(outcomes, ['accepted', 'replayed', 'replayed', 'superseded_previous', 'refused_payload_mismatch',
                                    'accepted', None, 'refused_already_applied', 'refused_stale_version', None])

    def test_fingerprint_ignores_key_order_not_values(self):
        self.assertEqual(fingerprint({'a': 1, 'b': 2}), fingerprint({'b': 2, 'a': 1}))
        self.assertNotEqual(fingerprint({'amount': 24.0}), fingerprint({'amount': 24.5}))

    def test_revision_after_effect_is_refused_even_when_identical_payload_differs_only_in_version(self):
        r = VersionedReceiver()
        r.submit({'intent_id': 'x', 'version': 1, 'payload': {'amount': 5}})
        r.settle()
        self.assertEqual(r.submit({'intent_id': 'x', 'version': 2, 'payload': {'amount': 5}})['outcome'], 'refused_already_applied')
        self.assertEqual(r.submit({'intent_id': 'x', 'version': 1, 'payload': {'amount': 5}})['outcome'], 'replayed')


if __name__ == '__main__':
    unittest.main()
