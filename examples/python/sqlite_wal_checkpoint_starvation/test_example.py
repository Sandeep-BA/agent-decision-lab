"""Tests for the WAL growth example. Author: Sandeep Belgavi. Uses 2,500 commits to stay quick."""
import unittest
import example

N = 2500
PAGE = 4096
WAL_LIMIT_PAGES = 1000          # default wal_autocheckpoint
FRAME = PAGE + 24               # a WAL frame is a 24-byte header plus one page


class WalGrowth(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = {n: example.run(n, N) for n in example.SCENARIOS}

    def test_without_reader_wal_stays_near_autocheckpoint_size(self):
        self.assertLessEqual(self.r['no_reader']['wal_peak_bytes'], 32 + (WAL_LIMIT_PAGES + 50) * FRAME)

    def test_held_reader_grows_wal_well_past_autocheckpoint(self):
        held = self.r['reader_held_open']
        self.assertGreater(held['wal_peak_bytes'], 2 * self.r['no_reader']['wal_peak_bytes'])
        ck = held['passive_while_reader_open']
        self.assertEqual(ck['busy'], 0, 'PASSIVE does not report busy, it just stops early')
        self.assertLess(ck['checkpointed_frames'], ck['log_frames'])

    def test_reader_gaps_let_checkpoints_finish(self):
        self.assertLess(self.r['reader_with_gaps']['wal_peak_bytes'], self.r['reader_held_open']['wal_peak_bytes'])

    def test_file_does_not_shrink_without_limit_or_truncate(self):
        held = self.r['reader_held_open']
        self.assertGreaterEqual(held['wal_bytes_after_reader_closed'], held['wal_bytes_at_end'])
        self.assertEqual(self.r['held_then_truncate']['wal_bytes_after_reader_closed'], 0)
        self.assertEqual(self.r['held_then_truncate']['truncate_result'], [0, 0, 0])
        self.assertEqual(self.r['held_then_size_limit']['wal_bytes_after_reader_closed'], 1048576)

    def test_no_rows_lost(self):
        for name, out in self.r.items():
            self.assertEqual(out['rows'], N if name == 'held_then_truncate' else N + 2, name)


if __name__ == '__main__':
    unittest.main()
