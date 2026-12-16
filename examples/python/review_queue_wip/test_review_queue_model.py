"""Expected-outcome tests for review_queue_model. Author: Sandeep Belgavi. Run: python -m unittest -v"""
import json
import unittest
from pathlib import Path

from review_queue_model import SCENARIOS, reviewq, pct

HERE = Path(__file__).resolve().parent


class ReviewQueueTest(unittest.TestCase):
    def test_no_limit_fills_queue_with_stale_proposals(self):
        r = reviewq({})
        self.assertEqual(r['outcome'], 'stale_proposals')
        self.assertEqual((r['capacityPerHour'], r['created'], r['approved'], r['expired']), (45, 475, 336, 78))
        self.assertEqual((r['p50Wait'], r['p90Wait'], r['waiting'], r['utilization']), (55, 60, 61, 98.8))

    def test_wip_limit_keeps_reviews_fresh(self):
        r = reviewq({'wipLimit': 12})
        self.assertEqual(r['outcome'], 'fresh_reviews')
        self.assertEqual((r['approved'], r['expired'], r['p50Wait'], r['unmade']), (357, 0, 7, 114))

    def test_drop_sends_same_cases_to_people(self):
        r = reviewq({'wipLimit': 12, 'policy': 'drop'})
        self.assertEqual((r['outcome'], r['dropped'], r['approved'], r['unmade']), ('cases_dropped', 114, 357, 0))

    def test_too_tight_limit_starves_reviewers(self):
        self.assertEqual(reviewq({'wipLimit': 3})['utilization'], 44.2)
        self.assertEqual(reviewq({'wipLimit': 6})['approved'], 318)
        r8 = reviewq({'wipLimit': 8})
        self.assertEqual((r8['outcome'], r8['utilization'], r8['p50Wait']), ('fresh_reviews', 99.2, 2))

    def test_long_validity_hides_growth(self):
        r = reviewq({'ttlMinutes': 240})
        self.assertEqual((r['outcome'], r['expired'], r['waiting'], r['p90Wait']), ('queue_growing', 0, 118, 107))

    def test_conservation(self):
        # every proposal created is approved, discarded as stale, or still waiting
        for name, o in SCENARIOS.items():
            r = reviewq(o)
            self.assertEqual(r['approved'] + r['expired'] + r['waiting'], r['created'], name)

    def test_matches_recorded_expected_output(self):
        expected = json.loads((HERE / 'expected_output.json').read_text(encoding='utf-8'))
        for name, o in SCENARIOS.items():
            self.assertEqual(reviewq(o), expected[name], name)

    def test_invalid_input(self):
        for bad in ({'reviewers': 0}, {'policy': 'queue'}, {'agentRate': 1.5}, {'wipLimit': True}):
            with self.assertRaises(ValueError):
                reviewq(bad)

    def test_percentile(self):
        self.assertEqual(pct([5, 1, 3, 2, 4], 50), 3)
        self.assertEqual(pct([], 90), 0)


if __name__ == '__main__':
    unittest.main()
