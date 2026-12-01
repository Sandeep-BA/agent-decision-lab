"""Expected outcomes for this example. Author: Sandeep Belgavi."""
import json
import unittest

import example
import budget


class ExampleTest(unittest.TestCase):
    def setUp(self):
        self.result = json.loads(json.dumps(example.main()))

    def test_matches_recorded_output(self):
        with open('expected.json', encoding='utf-8') as f:
            self.assertEqual(self.result, json.load(f))

    def test_low_cap_wastes_most_billed_output(self):
        m = self.result['fixed_2000']
        self.assertEqual((m['cut_before_answer'], m['cut_mid_answer'], m['wasted_share_pct']), (278, 15, 70.5))

    def test_retrying_a_low_cap_costs_more_than_a_high_cap(self):
        self.assertGreater(self.result['fixed_2000_retry_once']['billed_output_tokens'], 0)
        self.assertLess(self.result['fixed_2000_retry_once']['answers'] + self.result['fixed_2000_retry_once']['answers_after_retry'],
                        self.result['fixed_25000']['answers'])

    def test_measured_caps(self):
        self.assertEqual(self.result['caps_from_calibration'], {'order_lookup': 1000, 'return_policy_question': 5500, 'refund_reconciliation': 24100})
        self.assertEqual(self.result['per_class_p95']['incomplete_share_pct'], 1.8)

    def test_classify_never_treats_incomplete_as_an_answer(self):
        r = budget.respond({'reasoning': 3000, 'answer': 200}, 2000)
        self.assertEqual((r['status'], r['visible_tokens'], budget.classify(r)), ('incomplete', 0, 'cut_before_answer'))
        self.assertEqual(budget.classify(budget.respond({'reasoning': 1900, 'answer': 200}, 2000)), 'cut_mid_answer')


if __name__ == '__main__':
    unittest.main()
