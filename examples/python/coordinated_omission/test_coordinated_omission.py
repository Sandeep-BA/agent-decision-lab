"""Tests for the coordinated-omission model and correction. Author: Sandeep Belgavi.
Run: python -m unittest -v      (add RUN_PROBE=1 to also run the 20 s live probe shape check)"""
import os
import unittest

from co_model import backfill, percentile, simulate, summarize


class ModelTest(unittest.TestCase):
    def test_closed_loop_one_connection_hides_the_stall(self):
        s = summarize(simulate(mode='closed', connections=1), 100, 10, 1)
        self.assertEqual((s['requests_sent'], s['missing']), (901, 99))
        self.assertEqual(s['from_send'][99], 2.0)
        self.assertEqual(s['corrected'][99], 902.0)
        self.assertEqual(s['slower_than_100ms_from_send'], 1)

    def test_more_connections_do_not_fix_it(self):
        s = summarize(simulate(mode='closed', connections=10), 100, 10, 10)
        self.assertEqual(s['requests_sent'], 919)
        self.assertEqual(s['from_send'][99], 912.0)
        self.assertLess(s['slower_than_100ms_from_send'], 100)

    def test_open_loop_measures_every_intended_request(self):
        s = summarize(simulate(mode='open'), 100, 10, 10 ** 9)
        self.assertEqual((s['requests_sent'], s['missing']), (1000, 0))
        self.assertEqual(s['from_send'][99], 902.0)
        self.assertEqual(s['slower_than_100ms_from_send'], 91)  # requests sent in the last 98 ms of the stall wait under 100 ms

    def test_backfill(self):
        self.assertEqual(backfill([35.0], 10.0), [35.0, 25.0, 15.0])
        self.assertEqual(backfill([5.0, 9.9], 10.0), [5.0, 9.9])

    def test_percentile_nearest_rank(self):
        self.assertEqual(percentile([1, 2, 3, 4], 50), 2)
        self.assertEqual(percentile([1, 2, 3, 4], 99), 4)
        self.assertEqual(percentile([], 50), 0.0)

    def test_invalid_input(self):
        with self.assertRaises(ValueError):
            simulate(rate=0)
        with self.assertRaises(ValueError):
            simulate(mode='half-open')


@unittest.skipUnless(os.environ.get('RUN_PROBE') == '1', 'set RUN_PROBE=1 to run the 20 s live probe')
class ProbeShapeTest(unittest.TestCase):
    def test_live_probe_shape(self):
        import co_probe
        closed, opened = co_probe.run('closed'), co_probe.run('open')
        self.assertLess(len(closed), 960)            # the closed loop skipped sends during the stall
        self.assertEqual(len(opened), 1000)          # the open loop sent all of them
        self.assertLessEqual(sum(v > 100 for v in closed), 3)
        self.assertGreaterEqual(sum(v > 100 for v in opened), 80)


if __name__ == '__main__':
    unittest.main()
