"""Tests for the watermark backfill simulation. Author: Sandeep Belgavi."""
import json
import unittest
from pathlib import Path

import cdc_snapshot as c


class WatermarkTests(unittest.TestCase):
    def test_recorded_output(self):
        recorded = json.loads(Path(__file__).with_name('expected_output.json').read_text(encoding='utf-8'))
        self.assertEqual(recorded['naive'], c.check(*c.run_naive(7)))
        self.assertEqual(recorded['watermark'], c.check(*c.run_watermark(7)))
        self.assertEqual(recorded['survey'], c.survey())

    def test_naive_reader_leaves_order_7_stale_on_seed_7(self):
        self.assertIn(7, c.check(*c.run_naive(7))['stale_keys'])

    def test_watermark_reader_is_correct_for_every_seed(self):
        for seed in range(500):
            result = c.check(*c.run_watermark(seed))
            self.assertEqual(result, {'stale_keys': [], 'version_regressions': 0}, seed)

    def test_eviction_is_what_makes_it_correct(self):
        self.assertTrue(any(c.check(*c.run_watermark(s, evict=False))['stale_keys'] for s in range(50)))

    def test_delete_inside_window_stays_deleted(self):
        # Find a seed where a delete is committed between a low and a high watermark.
        for seed in range(500):
            src, out = c.run_watermark(seed)
            inside, depth = False, 0
            for e in src.log:
                if e[0] == 'wm':
                    depth ^= 1
                elif depth and e[3] is None:
                    inside = True
                    key = e[1]
                    break
            if inside:
                self.assertNotIn(key, c.apply(out))
                self.assertNotIn(key, src.table)
                return
        self.fail('no seed with a delete inside a window')

    def test_duplicates_are_allowed_but_never_older(self):
        src, out = c.run_watermark(3)
        self.assertEqual(c.regressions(out), 0)


if __name__ == '__main__':
    unittest.main()
