"""Tests: a pool-job waiter starves a one-worker pool; a Future waiter does not. Author: Sandeep Belgavi."""
import unittest

from waiter_pool import run_step


class WaiterTests(unittest.TestCase):
    def test_pool_job_waiter_blocks_single_worker(self):
        r = run_step(1, 1, "pool_job", timeout=0.6)
        self.assertIsNone(r["first_output_after_s"])   # the waiter timed out holding the only worker

    def test_future_waiter_streams_with_single_worker(self):
        r = run_step(1, 1, "future", timeout=2.0)
        self.assertIsNotNone(r["first_output_after_s"])
        self.assertEqual(r["tasks_done"], 1)

    def test_pool_job_waiter_halves_two_workers(self):
        r = run_step(2, 2, "pool_job", timeout=2.0, task_seconds=0.3)
        f = run_step(2, 2, "future", timeout=2.0, task_seconds=0.3)
        self.assertEqual(r["tasks_done"], 2)
        self.assertGreaterEqual(r["total_s"], 0.55)      # the second task waited for the first worker
        self.assertLess(f["total_s"], 0.5)               # both tasks ran at once


if __name__ == "__main__":
    unittest.main()
