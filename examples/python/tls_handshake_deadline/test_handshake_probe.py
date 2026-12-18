"""Tests for handshake_probe.py (needs the openssl CLI). Author: Sandeep Belgavi."""
import shutil
import unittest

import handshake_probe as hp


@unittest.skipUnless(shutil.which('openssl'), 'openssl CLI not on PATH')
class HandshakeProbeTest(unittest.TestCase):
    def test_without_deadline_stalled_handshakes_hold_workers(self):
        r = hp.run(0.0, stalled=3, window=1.0)
        self.assertEqual(r['healthy_reply'], 'ok CASE-4103')
        self.assertEqual(r['workers_stuck_in_handshake_after_window'], 3)
        self.assertEqual(r['stalled_handshakes_ended_at_s'], [])

    def test_deadline_frees_every_stalled_worker(self):
        r = hp.run(0.4, stalled=3, window=1.2)
        self.assertEqual(r['healthy_reply'], 'ok CASE-4103')
        self.assertEqual(r['workers_stuck_in_handshake_after_window'], 0)
        self.assertEqual(len(r['stalled_handshakes_ended_at_s']), 3)
        self.assertTrue(all(0.35 <= t <= 1.2 for t in r['stalled_handshakes_ended_at_s']))


if __name__ == '__main__':
    unittest.main()
