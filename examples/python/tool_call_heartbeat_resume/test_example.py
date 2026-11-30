"""Offline tests for the heartbeat and resume simulation. Author: Sandeep Belgavi."""
import unittest
import example as ex


class HeartbeatResumeTest(unittest.TestCase):
    def setUp(self):
        self.c = ex.cases()

    def test_without_heartbeat_a_dead_worker_is_noticed_only_at_start_to_close(self):
        self.assertEqual(self.c['no_heartbeat_30min']['detected_after_crash_s'], 1590)
        self.assertEqual(self.c['no_heartbeat_30min']['chunks_repeated'], 7)

    def test_heartbeat_finds_the_crash_in_one_timeout(self):
        self.assertEqual(self.c['heartbeat_no_details']['detected_after_crash_s'], 90)

    def test_details_are_what_avoid_repeating_work(self):
        self.assertEqual(self.c['heartbeat_no_details']['attempt2_starts_at_chunk'], 1)
        self.assertEqual(self.c['heartbeat_with_details']['attempt2_starts_at_chunk'], 8)
        self.assertLess(self.c['heartbeat_with_details']['total_s'], self.c['heartbeat_no_details']['total_s'])

    def test_heartbeat_timeout_is_capped_at_start_to_close(self):
        self.assertEqual(self.c['heartbeat_timeout_above_limit']['detected_after_crash_s'], 390)
        self.assertEqual(self.c['heartbeat_timeout_above_limit']['attempt2_starts_at_chunk'], 8)

    def test_lagging_details_need_idempotent_chunk_writes(self):
        up, ins = ex.two_attempts(True, 1), ex.two_attempts(False, 1)
        self.assertEqual(up['resume_chunk'], 7)
        self.assertEqual((up['distinct_records'], up['rows_stored']), (1200, 1200))
        self.assertEqual((ins['distinct_records'], ins['rows_stored']), (1200, 1300))

    def test_no_lag_no_duplicates_even_for_inserts(self):
        self.assertEqual(ex.two_attempts(False, 0)['rows_stored'], 1200)


if __name__ == '__main__':
    unittest.main()
