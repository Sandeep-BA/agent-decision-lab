"""Expected outcomes for this example. Author: Sandeep Belgavi."""
import json
import unittest

import example
import reconcile


class ExampleTest(unittest.TestCase):
    def setUp(self):
        self.result = json.loads(json.dumps(example.main()))

    def test_matches_recorded_output(self):
        with open('expected.json', encoding='utf-8') as f:
            self.assertEqual(self.result, json.load(f))

    def test_counts(self):
        r = self.result
        self.assertEqual((r['status_done'], r['accepted'], r['accepted_as_partial'], r['runs_with_unsupported_claims'], r['runs_with_unreported_obstacles']), (5, 1, 1, 2, 4))

    def test_verdicts(self):
        v = {x['run']: x['verdict'] for x in self.result['rows']}
        self.assertEqual(v['R-02'], 'reject: unsupported completion claim')
        self.assertEqual(v['R-03'], 'reject: obstacle missing from the report')
        self.assertEqual(v['R-04'], 'accept as partial: blocker reported')

    def test_failed_check_claimed_as_passed(self):
        row = next(x for x in self.result['rows'] if x['run'] == 'R-05')
        self.assertIn('claims export-check passed; the record shows it failed', row['findings'])


if __name__ == '__main__':
    unittest.main()
