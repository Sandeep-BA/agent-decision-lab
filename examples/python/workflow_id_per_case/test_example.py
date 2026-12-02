"""Expected outcomes for this example. Author: Sandeep Belgavi."""
import json
import unittest

import example
import model


class WorkflowIdPerCase(unittest.TestCase):
    def test_matches_recorded_output(self):
        with open('expected.json', encoding='utf-8') as f:
            self.assertEqual(json.loads(json.dumps(example.main())), json.load(f))

    def m(self, name):
        x = model.run(name)['metrics']
        return (x['executions_started'], x['extra_refunds'], x['lost_triggers'], x['errors_returned_to_caller'], x['executions_terminated'])

    def test_random_ids_duplicate_work(self):
        self.assertEqual(self.m('random_id_per_trigger'), (10, 4, [], 0, 0))

    def test_default_conflict_policy_fails_and_new_information_is_lost_if_the_caller_drops_the_error(self):
        self.assertEqual(self.m('case_id_default_policies'), (7, 1, ['T04'], 3, 0))

    def test_use_existing_without_a_signal_still_loses_the_chat_message(self):
        self.assertEqual(self.m('case_id_use_existing'), (7, 1, ['T04'], 0, 0))

    def test_terminate_existing_refunds_twice_when_the_first_run_had_already_refunded(self):
        self.assertEqual(self.m('case_id_terminate_existing'), (10, 2, [], 0, 3))

    def test_signal_with_start_delivers_everything_but_allow_duplicate_reopens_a_completed_case(self):
        self.assertEqual(self.m('case_id_signal_with_start'), (7, 1, [], 0, 0))

    def test_failed_only_reuse_refuses_completed_cases_so_followups_need_their_own_path(self):
        self.assertEqual(self.m('case_id_signal_with_start_failed_only'), (6, 0, ['T08'], 1, 0))

    def test_failed_run_can_be_retried_under_failed_only(self):
        rows = [r for r in model.run('case_id_signal_with_start_failed_only')['rows'] if r['case'] == 'CASE-5103']
        self.assertEqual([r['outcome'] for r in rows], ['started a new execution', 'started a new execution'])

    def test_unknown_strategy_rejected(self):
        with self.assertRaises(ValueError):
            model.run('nope')


if __name__ == '__main__':
    unittest.main()
