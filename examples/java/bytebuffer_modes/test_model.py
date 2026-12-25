"""Tests for model.py. Author: Sandeep Belgavi.

The cross-check against a real ByteBuffer runs when JAVA (path to a JDK 11+ `java`) is set or `java` is on PATH.
"""
import json
import os
import shutil
import subprocess
import unittest
from pathlib import Path

import model

HERE = Path(__file__).parent


def java_bin():
    return os.environ.get('JAVA') or shutil.which('java')


class ModelTests(unittest.TestCase):
    def test_default_accounts_for_every_byte(self):
        r = model.run()
        self.assertEqual((r['outcome'], r['records_ok'], r['delivered'], r['garbage']), ('all bytes accounted for', 3, 25, 0))

    def test_clear_after_partial_parse_corrupts_records(self):
        r = model.run({'prep': 'clear'})
        self.assertEqual(r['records_ok'], 0)
        self.assertEqual(r['corrupted'], ['02 ok', '3 ok', ' ok'])

    def test_missing_flip_sends_zero_bytes(self):
        r = model.run({'flip': 'no'})
        self.assertEqual((r['delivered'], r['garbage']), (0, 7))

    def test_single_write_truncates(self):
        r = model.run({'writeMode': 'single'})
        self.assertEqual((r['outcome'], r['delivered']), ('message truncated', 10))

    def test_record_longer_than_buffer_stalls(self):
        self.assertTrue(model.run({'capacity': 8})['reader_error'])

    def test_every_compact_vector_with_room_parses_all_records(self):
        for v in model.vectors():
            i = v['input']
            if i['prep'] == 'compact' and i['flip'] == 'yes' and i['capacity'] >= 13:
                self.assertEqual(v['records_ok'], 3, i)

    def test_vectors_file_is_current(self):
        self.assertEqual(json.loads((HERE / 'vectors.json').read_text()), model.vectors())

    def test_bad_input_rejected(self):
        for bad in ({'capacity': 4}, {'prep': 'rewind'}, {'chunk': True}):
            with self.assertRaises(ValueError):
                model.run(bad)

    @unittest.skipUnless(java_bin(), 'no java on PATH and JAVA not set')
    def test_matches_real_bytebuffer(self):
        cases = [{'capacity': c, 'chunk': k, 'prep': p, 'flip': f, 'writeMax': 10, 'writeMode': m}
                 for c in (8, 16, 32) for k in (5, 7) for p in ('compact', 'clear', 'none') for f in ('yes', 'no') for m in ('loop', 'single')]
        for i in cases[::3]:
            out = subprocess.run([java_bin(), str(HERE / 'ReaderSim.java'), str(i['capacity']), str(i['chunk']), i['prep'], i['flip'],
                                  str(i['writeMax']), i['writeMode']], capture_output=True, text=True, check=True).stdout.strip()
            r = model.run(i)
            want = (f"records={r['records_ok']}/{len(r['corrupted'])} stalled={str(bool(r['reader_error'])).lower()} "
                    f"delivered={r['delivered']} zeros={r['garbage']}")
            self.assertEqual(out, want, i)


if __name__ == '__main__':
    unittest.main()
