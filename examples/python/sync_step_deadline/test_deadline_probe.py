"""Tests for deadline_probe.py against langgraph 1.3.4. Author: Sandeep Belgavi.

Timing bounds are generous so that a slow machine does not fail them; the probe uses WORK=1.0 s and DEADLINE=0.25 s.
"""
import unittest

import deadline_probe as dp


class DeadlineProbeTest(unittest.TestCase):
    def test_invoke_waits_for_the_sync_node_and_warns(self):
        r = dp.run_scenario('invoke_sync_node')
        self.assertEqual(r['outcome'], 'TimeoutError')
        self.assertGreaterEqual(r['caller_back_s'], 0.95)
        self.assertIsNotNone(r['node_finished_at_s'])
        self.assertIn('LangGraphDeprecatedSinceV13', r['warnings'])

    def test_ainvoke_raises_at_the_deadline_but_sync_node_finishes(self):
        r = dp.run_scenario('ainvoke_sync_node')
        self.assertEqual(r['outcome'], 'TimeoutError')
        self.assertLess(r['await_raised_s'], 0.7)
        self.assertIsNotNone(r['node_finished_at_s'])   # the side effect still happened
        self.assertEqual(r['warnings'], [])

    def test_ainvoke_cancels_an_async_node(self):
        r = dp.run_scenario('ainvoke_async_node')
        self.assertEqual(r['outcome'], 'TimeoutError')
        self.assertLess(r['caller_back_s'], 0.7)
        self.assertIsNone(r['node_finished_at_s'])

    def test_no_timeout_when_work_fits(self):
        r = dp.run_scenario('ainvoke_async_node', work=0.05, deadline=1.0)
        self.assertEqual(r['outcome'], 'returned reply for CASE-4102')


if __name__ == '__main__':
    unittest.main()
