"""Expected-outcome tests for limitrange_model. Author: Sandeep Belgavi. Run: python -m unittest -v"""
import json
import unittest
from pathlib import Path

from limitrange_model import DOC_EXAMPLE, LimitRangeItem, admit, run

HERE = Path(__file__).resolve().parent


class LimitRangeItemDefaultingTest(unittest.TestCase):
    def test_max_only_becomes_default_and_default_request(self):
        d = LimitRangeItem(max=1000).defaulted()
        self.assertEqual((d.default, d.default_request), (1000, 1000))

    def test_min_only_sets_default_request_and_no_limit(self):
        d = LimitRangeItem(min=250).defaulted()
        self.assertEqual((d.default, d.default_request), (None, 250))

    def test_default_limit_wins_over_min_for_default_request(self):
        d = LimitRangeItem(min=100, default=500).defaulted()
        self.assertEqual(d.default_request, 500)


class AdmissionTest(unittest.TestCase):
    def test_documented_conflict(self):
        r = admit(DOC_EXAMPLE, 700, None)
        self.assertFalse(r.admitted)
        self.assertEqual((r.request, r.limit), (700, 500))
        self.assertIn('must be less than or equal to cpu limit', r.error)

    def test_both_set_is_admitted(self):
        self.assertTrue(admit(DOC_EXAMPLE, 700, 700).admitted)

    def test_limit_only_copies_request_before_admission(self):
        r = admit(DOC_EXAMPLE, None, 800)
        self.assertEqual((r.admitted, r.request, r.annotation), (True, 800, ''))

    def test_annotation_lists_filled_fields(self):
        r = admit(DOC_EXAMPLE, None, None)
        self.assertEqual(r.annotation, 'LimitRanger plugin set: cpu request for container app; cpu limit for container app')

    def test_object_validation_runs_before_limitrange_validation(self):
        # request above limit AND limit above max: the Invalid error comes first
        r = admit(DOC_EXAMPLE, 3000, 2000)
        self.assertIn('must be less than or equal to cpu limit', r.error)

    def test_max_and_min_messages(self):
        self.assertEqual(admit(DOC_EXAMPLE, None, 2000).error, 'maximum cpu usage per Container is 1, but limit is 2')
        self.assertEqual(admit(DOC_EXAMPLE, 50, 500).error, 'minimum cpu usage per Container is 100m, but request is 50m')

    def test_ratio_must_cover_smallest_request(self):
        lr4 = LimitRangeItem(max=2000, min=100, default=1000, default_request=250, max_ratio=4)
        lr10 = LimitRangeItem(max=2000, min=100, default=1000, default_request=250, max_ratio=10)
        self.assertEqual([admit(lr4, q, None).admitted for q in (100, 200, 250, 700, 1000)], [False, False, True, True, True])
        self.assertEqual([admit(lr10, q, None).admitted for q in (100, 200, 250, 700, 1000)], [True] * 5)
        self.assertFalse(admit(lr10, 1200, None).admitted)

    def test_no_limitrange_changes_nothing(self):
        r = admit(None, None, None)
        self.assertEqual((r.admitted, r.request, r.limit, r.annotation), (True, None, None, ''))

    def test_matches_recorded_expected_output(self):
        expected = json.loads((HERE / 'expected_output.json').read_text(encoding='utf-8'))
        self.assertEqual(run(), expected)


if __name__ == '__main__':
    unittest.main()
