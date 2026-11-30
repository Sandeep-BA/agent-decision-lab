"""Tests for the Nagle and delayed-ACK model. Author: Sandeep Belgavi."""
import unittest
import model as M


def m(name, **over):
    return M.run_preset(name, **over)['metrics']


class NagleTest(unittest.TestCase):
    def test_write_write_read_waits_four_delays_plus_the_timer(self):
        for d in (0.25, 1, 40):
            for t in (40, 200):
                self.assertEqual(m('write_write_read', oneWay=d, delack=t)['latencyMs'], M.fmt(4 * d + t))

    def test_each_fix_removes_the_stall(self):
        for name in ('nodelay', 'coalesced', 'cork'):
            self.assertEqual((m(name)['latencyMs'], m(name)['pureAcks']), ('0.5', 0), name)
        self.assertEqual(m('quickack_server')['latencyMs'], '1')

    def test_two_full_segments_force_an_ack(self):
        self.assertEqual(m('large_body')['latencyMs'], '1')
        self.assertEqual(m('large_body', ackEvery=3)['latencyMs'], '41')

    def test_a_write_after_the_ack_is_not_held(self):
        self.assertTrue(m('write_write_read', events='0 40\n50 60')['verdict'].startswith('no'))

    def test_bad_input_is_rejected(self):
        for bad in ('', '0', '0 -5', '0 40 1'):
            with self.assertRaises(ValueError):
                M.simulate(dict(M.BASE), bad)


if __name__ == '__main__':
    unittest.main()
