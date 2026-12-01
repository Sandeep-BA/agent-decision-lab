"""Expected outcomes for this example. Author: Sandeep Belgavi."""
import json
import unittest

import example
import saga


class ExampleTest(unittest.TestCase):
    def setUp(self):
        self.result = json.loads(json.dumps(example.main()))

    def test_matches_recorded_output(self):
        with open('expected.json', encoding='utf-8') as f:
            self.assertEqual(self.result, json.load(f))

    def test_fire_and_forget_claims_success_on_inconsistent_orders(self):
        self.assertEqual(self.result['fire_and_forget']['summary']['claimed_compensated_but_inconsistent'], 4)

    def test_improvised_undo_returns_money_twice_after_an_unknown_outcome(self):
        s = self.result['agent_improvises']['summary']
        self.assertEqual(s['money_returned_twice'], 1)
        row = next(r for r in self.result['agent_improvises']['rows'] if r['order'] == 'BB-1503')
        self.assertEqual(row['money_returned_times'], 2)

    def test_deterministic_policy_never_lies_and_parks_two(self):
        s = self.result['deterministic']['summary']
        self.assertEqual((s['claimed_compensated_but_inconsistent'], s['money_returned_twice'], s['parked_for_repair'], s['consistent']), (0, 0, 2, 4))

    def test_parked_orders_still_ran_independent_compensations(self):
        row = next(r for r in self.result['deterministic']['rows'] if r['order'] == 'BB-1504')
        self.assertEqual((row['money_returned_times'], row['label_voided'], row['stock_released']), (1, False, True))


if __name__ == '__main__':
    unittest.main()
