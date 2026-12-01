"""Expected outcomes for this example. Author: Sandeep Belgavi."""
import json
import unittest

import example
import evalclock


class ExampleTest(unittest.TestCase):
    def setUp(self):
        self.result = json.loads(json.dumps(example.main()))

    def test_matches_recorded_output(self):
        with open('expected.json', encoding='utf-8') as f:
            self.assertEqual(self.result, json.load(f))

    def test_wall_clock_cases_rot(self):
        self.assertEqual(self.result['runs']['2026-10-31']['wall_clock_failures'], ['CASE-6103'])
        self.assertEqual(len(self.result['runs']['2026-11-18']['wall_clock_failures']), 4)

    def test_pinned_cases_do_not(self):
        for run in self.result['runs'].values():
            self.assertEqual((run['pinned_failures'], run['pinned_passes']), ([], 6))

    def test_boundary_runs_catch_an_off_by_one(self):
        self.assertEqual(self.result['off_by_one_caught_by']['boundary_runs'], ['CASE-6101/day 30'])

    def test_rule_itself(self):
        from datetime import date
        self.assertTrue(evalclock.eligible(date(2026, 9, 20), date(2026, 10, 20)))
        self.assertFalse(evalclock.eligible(date(2026, 9, 19), date(2026, 10, 20)))


if __name__ == '__main__':
    unittest.main()
