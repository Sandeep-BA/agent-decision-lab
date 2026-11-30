"""Tests for the thought-part re-baseline. Author: Sandeep Belgavi."""
import json
import unittest
from pathlib import Path
import rebaseline as R

HERE = Path(__file__).resolve().parent
CASES = json.loads((HERE / 'fixtures.json').read_text(encoding='utf-8'))


class ThoughtPartTest(unittest.TestCase):
    def test_visible_text_skips_thoughts_and_old_text_keeps_them(self):
        c = CASES[0]['response']
        self.assertNotIn('store credit', R.visible_text(c))
        self.assertIn('store credit', R.all_text(c))

    def test_thought_only_response_becomes_empty(self):
        self.assertEqual(R.visible_text(CASES[2]['response']), '')

    def test_scores_move_in_both_directions_while_the_mean_stays_put(self):
        r = R.rebaseline(CASES)
        moved = {x['case']: (x['old'], x['new']) for x in r['rows'] if x['moved']}
        self.assertEqual(moved['CASE-4127 refund eligible'], (0.0, 1.0))
        self.assertEqual(moved['CASE-4130 return window'], (1.0, 0.0))
        self.assertEqual(moved['CASE-4133 thought only'], (1.0, 0.0))
        self.assertEqual((r['moved'], r['mean_old'], r['mean_new']), (4, 0.6, 0.6))

    def test_responses_without_thoughts_never_move(self):
        r = R.rebaseline(CASES)
        self.assertTrue(all(not x['moved'] for x in r['rows'] if x['thought_parts'] == 0))

    def test_recorded_adk_probes_show_the_same_split(self):
        old = json.loads((HERE / 'live' / 'recorded_adk_2_14_0.json').read_text(encoding='utf-8'))['results']
        new = json.loads((HERE / 'live' / 'recorded_adk_main_dd7161f.json').read_text(encoding='utf-8'))['results']
        self.assertIn('Plan:', old['thought_then_answer'])
        self.assertNotIn('Plan:', new['thought_then_answer'])
        self.assertEqual(new['thought_only'], '')
        self.assertEqual(old['answer_only'], new['answer_only'])

    def test_expected_output(self):
        exp = json.loads((HERE / 'expected.json').read_text(encoding='utf-8'))
        self.assertEqual(exp, R.rebaseline(CASES))


if __name__ == '__main__':
    unittest.main()
