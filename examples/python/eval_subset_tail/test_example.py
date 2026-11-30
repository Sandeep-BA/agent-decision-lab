"""Tests for the eval subset tail study (deterministic seeds). Author: Sandeep Belgavi."""
import json, unittest
from pathlib import Path
import example as X

R = X.study()
EXPECTED = json.loads((Path(__file__).resolve().parent / 'expected.json').read_text(encoding='utf-8'))


class SubsetTailTest(unittest.TestCase):
    def test_reproducible(self):
        self.assertEqual(json.loads(json.dumps(R)), EXPECTED)

    def test_typical_error_small_tail_large(self):
        e = R['methods']['random']['abs_error']
        self.assertLessEqual(e['p50'], 0.04)
        self.assertGreaterEqual(e['p99'], 4 * e['p50'])

    def test_stratification_cuts_the_tail_not_the_median(self):
        r, s = R['methods']['random'], R['methods']['stratified']
        self.assertEqual(r['abs_error']['p50'], s['abs_error']['p50'])
        self.assertLess(s['share_error_over_10_points'], r['share_error_over_10_points'] * 0.6)

    def test_probe_matching_cuts_the_worst_case(self):
        self.assertLess(R['methods']['probe_matched']['abs_error']['p100'], R['methods']['random']['abs_error']['p100'])

    def test_forty_cases_cannot_rank_a_six_point_gap(self):
        for m in R['methods'].values():
            self.assertGreater(m['share_ranking_not_preserved'], 0.2)

    def test_bigger_subsets_shrink_p95(self):
        b = R['random_by_size']
        self.assertGreater(b['40']['p95'] if '40' in b else b[40]['p95'], b[200]['p95'] if 200 in b else b['200']['p95'])


if __name__ == '__main__':
    unittest.main()
