"""Tests for range_cleanup.py. Author: Sandeep Belgavi."""
import unittest

import range_cleanup as rc


class RangeCleanupTest(unittest.TestCase):
    def test_single_statement_never_recovers_after_backlog(self):
        rows = rc.simulate('single')
        self.assertTrue(all(r['interrupted'] for r in rows))
        self.assertEqual([r['remaining'] for r in rows], [44000 + 4000 * i for i in range(8)])

    def test_batches_keep_progress_and_drain(self):
        rows = rc.simulate('batched')
        remaining = [r['remaining'] for r in rows]
        self.assertTrue(all(a > b for a, b in zip(remaining, remaining[1:5])))
        self.assertEqual(remaining[-1], 0)

    def test_single_statement_is_fine_without_a_backlog(self):
        old = rc.BACKLOG
        try:
            rc.BACKLOG = 0
            self.assertTrue(all(r['remaining'] == 0 and not r['interrupted'] for r in rc.simulate('single')))
        finally:
            rc.BACKLOG = old

    def test_interrupted_single_statement_deletes_nothing(self):
        self.assertEqual(rc.simulate('single', rounds=1)[0]['deleted'], 0)


if __name__ == '__main__':
    unittest.main()
