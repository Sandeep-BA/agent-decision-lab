"""Tests for the watermark extract model. Author: Sandeep Belgavi."""
import json
import unittest
from pathlib import Path
import model as M


def m(name, **over):
    return M.run_preset(name, **over)['metrics']


class WatermarkModelTest(unittest.TestCase):
    def test_naive_watermark_skips_the_late_commit_forever(self):
        r = M.run_preset('late_commit_naive')
        self.assertEqual(r['metrics']['missed'], 1)
        self.assertEqual([x['result'] for x in r['rows']], ['never delivered', 'delivered'])

    def test_lookback_must_exceed_the_gap_between_stamp_and_watermark(self):
        self.assertEqual(m('late_commit_lookback_short')['missed'], 1)
        r = m('late_commit_lookback_long')
        self.assertEqual((r['missed'], r['repeatedReads']), (0, 7))
        self.assertEqual(m('late_commit_lookback_short', lookback=31)['missed'], 0)

    def test_capping_at_the_oldest_open_transaction_catches_it(self):
        r = m('late_commit_capped')
        self.assertEqual((r['missed'], r['repeatedReads']), (0, 1))

    def test_commit_order_is_exactly_once(self):
        r = m('late_commit_commit_order')
        self.assertEqual((r['missed'], r['repeatedReads'], r['delivered']), (0, 0, 2))

    def test_an_idle_transaction_pins_the_capped_watermark(self):
        r = m('idle_transaction_capped')
        self.assertEqual((r['missed'], r['repeatedReads']), (0, 28))
        self.assertEqual(m('idle_transaction_capped', strategy='commit_order')['repeatedReads'], 0)

    def test_application_clock_stamps_defeat_the_cap(self):
        self.assertEqual(m('app_clock_stamp_capped')['missed'], 1)
        self.assertEqual(m('app_clock_stamp_capped', strategy='commit_order')['missed'], 0)

    def test_short_transactions_need_nothing_special(self):
        for s in M.STRATEGIES:
            self.assertEqual(m('short_transactions_naive', strategy=s)['missed'], 0, s)

    def test_validation(self):
        for bad in ('', 'A 1 2', 'A 5 5 4', 'A 1 1 2\nA 3 3 4', 'A x 1 2'):
            with self.assertRaises(ValueError):
                M.run_preset('late_commit_naive', events=bad)
        with self.assertRaises(ValueError):
            M.run_preset('late_commit_naive', strategy='magic')

    def test_expected_file_matches(self):
        exp = json.loads(Path(__file__).with_name('expected.json').read_text(encoding='utf-8'))
        self.assertEqual(exp, {k: M.run_preset(k)['metrics'] for k in M.PRESETS})


if __name__ == '__main__':
    unittest.main()
