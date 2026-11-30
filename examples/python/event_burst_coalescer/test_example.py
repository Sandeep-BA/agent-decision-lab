"""Tests for event_burst_coalescer. Author: Sandeep Belgavi."""
import json, unittest
from pathlib import Path
import example as ex

EVENTS = [tuple(e) for e in json.loads((Path(__file__).parent / 'fixtures.json').read_text(encoding='utf-8'))['events']]


class T(unittest.TestCase):
    def test_per_event_wakes_every_time(self):
        self.assertEqual(len(ex.replay(EVENTS)), 12)

    def test_table_rows(self):
        got = [(len(w), w[0]['at']) for w in (ex.replay(EVENTS, q, c) for q, c in [(10, 120), (20, 120), (20, 60)])]
        self.assertEqual(got, [(5, 26.0), (1, 100.0), (2, 60.0)])

    def test_single_wake_carries_latest_version_and_count(self):
        (w,) = ex.replay(EVENTS, 20, 120)
        self.assertEqual((w['version'], w['count']), (14, 12))
        self.assertIn('AddressChanged', w['kinds'])

    def test_max_wait_bounds_delay(self):
        for q, c in [(10, 120), (20, 60), (30, 40)]:
            wakes = ex.replay(EVENTS, q, c)
            self.assertLessEqual(wakes[0]['at'] - EVENTS[0][0], c)
            self.assertEqual(sum(w['count'] for w in wakes), len(EVENTS))

    def test_version_precondition(self):
        self.assertFalse(ex.send_with_version(15, 14)['sent'])
        self.assertTrue(ex.send_with_version(14, 14)['sent'])

    def test_entities_are_independent(self):
        evs = [(0, 'A', 1, 'x'), (1, 'B', 1, 'x'), (2, 'A', 2, 'y')]
        wakes = ex.replay(evs, 5, 60)
        self.assertEqual(sorted((w['entity'], w['count']) for w in wakes), [('A', 2), ('B', 1)])

    def test_expected_json(self):
        self.assertEqual(ex.summary(), json.loads((Path(__file__).parent / 'expected.json').read_text(encoding='utf-8')))


if __name__ == '__main__':
    unittest.main()
