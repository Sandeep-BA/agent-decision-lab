"""Expected outcomes for the approval order and budget restore model. Author: Sandeep Belgavi."""
import json
import unittest

import example
import runtime


class OrderAndBudgetTest(unittest.TestCase):
    def test_matches_expected_json(self):
        with open('expected.json', encoding='utf-8') as f:
            self.assertEqual(example.build(), json.load(f))

    def test_validate_first_never_prompts_for_invalid_arguments(self):
        for mode in ('carry', 'reset'):
            r = runtime.run('validate_first', mode, 5, 0)
            self.assertEqual((r['reviewer_prompts'], r['prompts_for_invalid_args']), (1, 0))

    def test_approve_first_wastes_two_prompts(self):
        r = runtime.run('approve_first', 'carry', 5, 0)
        self.assertEqual((r['reviewer_prompts'], r['prompts_for_invalid_args']), (3, 2))

    def test_invalid_arguments_never_reach_the_callback(self):
        for order in ('approve_first', 'validate_first'):
            self.assertEqual(runtime.run(order, 'carry', 10, 0)['callbacks_run'].count('refund'), 1)

    def test_carried_budget_holds_across_restarts(self):
        for restarts in (0, 1, 2, 5):
            r = runtime.run('validate_first', 'carry', 5, restarts)
            self.assertEqual((r['sampling_requests'], r['over_budget_by']), (5, 0), restarts)
            self.assertTrue(r['status'].startswith('stopped'))

    def test_reset_budget_overspends(self):
        r = runtime.run('validate_first', 'reset', 5, 2)
        self.assertEqual((r['status'], r['sampling_requests'], r['over_budget_by']), ('completed', 7, 2))

    def test_enough_budget_completes_either_way(self):
        for mode in ('carry', 'reset'):
            self.assertEqual(runtime.run('validate_first', mode, 7, 2)['status'], 'completed')


if __name__ == '__main__':
    unittest.main()
