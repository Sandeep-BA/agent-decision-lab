"""Tests: expected scenarios, agreement with the recorded Temporal probe, and invariants. Author: Sandeep Belgavi."""
import itertools
import json
import re
import unittest
from pathlib import Path

from fanout_model import DEFAULT, LIMIT, POLICIES, SCENARIOS, SHAPES, fanout

HERE = Path(__file__).parent


def recorded():
    text = (HERE / 'recorded_probe_output.txt').read_text(encoding='utf-8')
    return json.loads(text[text.index('{'):])


class FanoutModelTest(unittest.TestCase):
    def test_expected_output(self):
        expected = json.loads((HERE / 'expected_output.json').read_text(encoding='utf-8'))
        self.assertEqual({k: fanout(**{**DEFAULT, **v}) for k, v in SCENARIOS.items()}, expected)

    def test_activity_shape_equals_measurement(self):
        rec = recorded()
        r = fanout('activities', rec['n'], rec['batch'], rec['window'], 1, 2)
        self.assertEqual((r['parentEvents'], r['workflowTasks']), (rec['activities']['parent_events'], rec['activities']['workflow_tasks_completed']))

    def test_child_shapes_are_lower_bounds(self):
        rec = recorded()
        per = fanout('child_per_item', rec['n'], rec['batch'], rec['window'], 1, 2)
        bat = fanout('batched', rec['n'], rec['batch'], rec['window'], 1, 2)
        self.assertLessEqual(per['parentEvents'], rec['child_per_item']['parent_events'])
        self.assertLessEqual(bat['parentEvents'], rec['children_of_10']['parent_events'])
        self.assertLess(rec['children_of_10']['parent_events'], rec['activities']['parent_events'])

    def test_recorded_close_policies(self):
        self.assertEqual(recorded()['after_parent_terminated'], {'terminate': 'TERMINATED', 'request_cancel': 'COMPLETED', 'abandon': 'RUNNING'})

    def test_items_are_conserved(self):
        for shape, items, policy, stop in itertools.product(SHAPES, (1, 37, 3000), POLICIES, (0, 3, 30, 333)):
            r = fanout(shape, items, 100, 20, 10, 2, policy, stop)
            with self.subTest(shape=shape, items=items, policy=policy, stop=stop):
                self.assertLessEqual(r['itemsDone'] + r['halfDone'] + r['cancelledItems'], items)
                self.assertGreaterEqual(r['itemsDone'] + r['halfDone'] + r['cancelledItems'], items - 20 * 100)
                if policy == 'REQUEST_CANCEL' and shape != 'activities':  # activities have no close policy
                    self.assertEqual(r['halfDone'], 0)

    def test_batching_shrinks_the_parent(self):
        a, b = fanout('activities', 20000, 100, 20, 10, 2), fanout('batched', 20000, 100, 20, 10, 2)
        self.assertGreater(a['parentEvents'], LIMIT)
        self.assertLess(b['parentEvents'], 700)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            fanout('loop', 1, 1, 1, 1, 1)


if __name__ == '__main__':
    unittest.main()
