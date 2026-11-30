"""Timing tests for the relay modes, with wide margins so a slow machine still passes. Author: Sandeep Belgavi."""
import unittest
import probe

N, GAP = 6, 0.08  # the stream lasts about 0.48 s


class RelayTest(unittest.TestCase):
    def test_passthrough_and_flushed_gzip_deliver_the_first_event_at_once(self):
        for mode in ('direct', 'passthrough', 'gzip_flush'):
            r = probe.measure(mode, N, GAP)
            self.assertEqual(r['events'], N, mode)
            self.assertLess(r['first_event_s'], 0.2, mode)

    def test_buffering_relay_holds_a_small_stream_until_the_end(self):
        r = probe.measure('buffer', N, GAP)
        self.assertEqual(r['events'], N)
        self.assertGreater(r['first_event_s'], 0.4)
        self.assertEqual(r['bursts'], 1)

    def test_a_small_buffer_releases_events_in_groups(self):
        r = probe.measure('buffer', N, GAP, threshold=120)
        self.assertLess(r['first_event_s'], 0.4)
        self.assertGreater(r['bursts'], 1)

    def test_gzip_without_flush_holds_the_stream_inside_the_compressor(self):
        r = probe.measure('gzip', N, GAP)
        self.assertEqual(r['events'], N)
        self.assertGreater(r['first_event_s'], 0.4)


if __name__ == '__main__':
    unittest.main()
