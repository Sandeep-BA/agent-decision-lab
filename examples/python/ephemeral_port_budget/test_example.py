"""Tests for ephemeral_port_budget (loopback only). Author: Sandeep Belgavi."""
import json, unittest
from pathlib import Path
import example as ex


class T(unittest.TestCase):
    def test_linux_budget(self):
        b = ex.budget()
        self.assertEqual(b['ports'], 28232)
        self.assertEqual(b['max_new_connections_per_s'], 470.5)

    def test_wider_range_scales_linearly(self):
        self.assertEqual(ex.budget(1024, 65535)['ports'], 64512)

    def test_windows_exhaustion_time(self):
        self.assertLess(ex.seconds_until_exhausted(1700, 16384), 10)

    def test_reuse_opens_one_connection(self):
        c = ex.compare(50)
        self.assertEqual(c['new_connection_each'], {'requests': 50, 'ok': 50, 'connections_accepted': 50})
        self.assertEqual(c['persistent'], {'requests': 50, 'ok': 50, 'connections_accepted': 1})

    def test_expected_json(self):
        self.assertEqual(ex.summary(), json.loads((Path(__file__).parent / 'expected.json').read_text(encoding='utf-8')))


if __name__ == '__main__':
    unittest.main()
