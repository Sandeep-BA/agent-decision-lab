"""Expected outcomes for this example. Author: Sandeep Belgavi."""
import json
import unittest

import example
import model


class ExampleTest(unittest.TestCase):
    def setUp(self):
        self.result = json.loads(json.dumps(example.main()))

    def m(self, name):
        return self.result[name]['metrics']

    def test_matches_recorded_output(self):
        with open('expected.json', encoding='utf-8') as f:
            self.assertEqual(self.result, json.load(f))

    def test_coverage_gap_hides_incidents_no_threshold_can_find(self):
        self.assertEqual((self.m('baseline')['coverage_pct'], self.m('baseline')['incidents_without_monitoring']), (86.7, 2))
        for name in ('low_threshold', 'high_threshold', 'slow_review'):
            self.assertEqual(self.m(name)['incidents_without_monitoring'], 2)

    def test_lower_threshold_raises_recall_but_floods_one_reviewer(self):
        base, low = self.m('baseline'), self.m('low_threshold')
        self.assertGreater(low['flag_recall_pct'], base['flag_recall_pct'])
        self.assertEqual((low['flags_raised'], low['false_flags'], low['incidents_caught_in_time']), (25, 19, 2))
        self.assertEqual(self.m('low_threshold_two_reviewers')['incidents_caught_in_time'], 6)

    def test_review_speed_changes_review_results_only(self):
        base, slow = self.m('baseline'), self.m('slow_review')
        for k in ('coverage_pct', 'flag_recall_pct', 'flags_raised'):
            self.assertEqual(base[k], slow[k])
        self.assertLess(slow['incidents_caught_in_time'], base['incidents_caught_in_time'])

    def test_caught_never_exceeds_monitored_and_flagged(self):
        for seed in range(80):
            for th in (0, 40, 70, 100):
                m = model.run(dict(model.BASE, seed=seed, threshold=th))['metrics']
                monitored_incidents = m['incidents_total'] - m['incidents_without_monitoring']
                self.assertLessEqual(m['incidents_caught_in_time'], monitored_incidents)

    def test_more_reviewers_never_delay_fifo_review(self):
        for seed in range(40):
            one = model.run(dict(model.BASE, seed=seed, threshold=40))['metrics']
            two = model.run(dict(model.BASE, seed=seed, threshold=40, reviewers=2))['metrics']
            self.assertLessEqual(two['max_minutes_flag_to_review'], one['max_minutes_flag_to_review'])
            self.assertGreaterEqual(two['incidents_caught_in_time'], one['incidents_caught_in_time'])

    def test_rejects_bad_input(self):
        for bad in ({'order': 'lifo'}, {'unmonitored': 61}, {'reviewers': 0}, {'threshold': 101}, {'runs': 2.5}):
            with self.assertRaises(ValueError):
                model.run(dict(model.BASE, **bad))


if __name__ == '__main__':
    unittest.main()
