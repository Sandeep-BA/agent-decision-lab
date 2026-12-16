"""Tests for the bind matrix records and the listener helper. Author: Sandeep Belgavi.
Run: python -m unittest -v      (the live Windows checks run only on Windows)"""
import json
import socket
import sys
import unittest
from pathlib import Path

from listener import make_listener

HERE = Path(__file__).resolve().parent

# Microsoft Learn, "Using SO_REUSEADDR and SO_EXCLUSIVEADDRUSE", same-user table (Windows Server 2003 and later).
# Keys: (first option, first address, second option, second address) -> result of the second bind.
DOCUMENTED_SAME_USER = {
    ('default', 'wildcard', 'default', 'specific'): 'Success',
    ('default', 'wildcard', 'reuseaddr', 'wildcard'): 'ACCESS',
    ('default', 'wildcard', 'reuseaddr', 'specific'): 'Success',
    ('reuseaddr', 'wildcard', 'reuseaddr', 'wildcard'): 'Success',
    ('exclusive', 'wildcard', 'default', 'specific'): 'ACCESS',
    ('exclusive', 'wildcard', 'reuseaddr', 'specific'): 'ACCESS',
    ('exclusive', 'specific', 'default', 'wildcard'): 'Success',
}


class RecordedMatrixTest(unittest.TestCase):
    def setUp(self):
        data = json.loads((HERE / 'recorded_windows.json').read_text(encoding='utf-8'))
        self.rows = {(r['first_opt'], r['first_addr'], r['second_opt'], r['second_addr']): r['result'] for r in data['rows']}

    def test_all_36_combinations_recorded(self):
        self.assertEqual(len(self.rows), 36)

    def test_recording_matches_documented_cells(self):
        for key, want in DOCUMENTED_SAME_USER.items():
            self.assertEqual(self.rows[key], want, key)

    def test_exclusive_wildcard_blocks_every_second_bind(self):
        for (o1, a1, o2, a2), res in self.rows.items():
            if (o1, a1) == ('exclusive', 'wildcard'):
                self.assertNotEqual(res, 'Success', (o2, a2))


class ListenerTest(unittest.TestCase):
    def test_listener_binds_and_restarts_on_same_port(self):
        s = make_listener('127.0.0.1', 0)
        port = s.getsockname()[1]
        c = socket.create_connection(('127.0.0.1', port))
        conn, _ = s.accept()
        conn.close(); c.close(); s.close()
        s2 = make_listener('127.0.0.1', port)  # rebinding after close must work
        s2.close()

    @unittest.skipUnless(sys.platform == 'win32', 'Windows socket semantics')
    def test_windows_intruder_cannot_shadow_exclusive_listener(self):
        s = make_listener('0.0.0.0', 0)
        port = s.getsockname()[1]
        intruder = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        intruder.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        with self.assertRaises(OSError):
            intruder.bind(('127.0.0.1', port))
        intruder.close(); s.close()


if __name__ == '__main__':
    unittest.main()
