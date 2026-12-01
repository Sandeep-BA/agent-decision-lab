"""Expected outcomes for this example. Author: Sandeep Belgavi."""
import json
import unittest

import example
import model


class ExampleTest(unittest.TestCase):
    def setUp(self):
        self.result = json.loads(json.dumps(example.main()))

    def test_matches_recorded_output(self):
        with open('expected.json', encoding='utf-8') as f:
            self.assertEqual(self.result, json.load(f))

    def test_reading_immediately_acts_on_stale_views(self):
        m = self.result['read_immediately']['metrics']
        self.assertEqual((m['stale_decisions'], m['duplicate_effects'], m['correct_replies']), (28, 28, 12))

    def test_dedupe_hides_the_duplicate_but_not_the_stale_decision(self):
        m = self.result['read_immediately_dedupe']['metrics']
        self.assertEqual((m['stale_decisions'], m['duplicate_effects'], m['duplicates_suppressed']), (28, 0, 28))

    def test_waiting_for_the_position_is_correct_and_short(self):
        m = self.result['wait_for_position']['metrics']
        self.assertEqual((m['stale_decisions'], m['mean_wait_ms'], m['max_wait_ms']), (0, 35.0, 50))

    def test_stall_needs_a_timeout_policy(self):
        self.assertEqual(self.result['wait_stall_write_model']['metrics']['write_model_reads'], 21)
        self.assertEqual(self.result['wait_stall_report_pending']['metrics']['pending_replies'], 21)
        self.assertEqual(self.result['wait_stall_act_on_stale']['metrics']['duplicate_effects'], 21)

    def test_wait_never_acts_stale_without_a_timeout(self):
        for seed in range(100):
            p = dict(model.BASE, strategy='wait_for_position', timeout_ms=60000, apply_ms=60, seed=seed)
            self.assertEqual(model.run(p)['metrics']['stale_decisions'], 0)

    def test_rejects_bad_input(self):
        with self.assertRaises(ValueError):
            model.run(dict(model.BASE, poll_ms=5))


if __name__ == '__main__':
    unittest.main()
