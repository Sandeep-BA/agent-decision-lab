"""Tests: the model agrees with the recorded live probe, and the check never approves less than the store serves after the fix.

Author: Sandeep Belgavi.
"""
import json
import unittest
from pathlib import Path

from range_model import ENDS, FIXED, KEYS, VERSIONS, request

PROBE_NAMES = {'absent': 'key foo, range_end absent', 'empty': 'key foo, range_end present and empty',
               'zero': 'key foo, range_end "\\x00"', 'prefix': 'key foo, range_end "fop" (prefix foo)'}


class RangeModelTest(unittest.TestCase):
    def test_matches_recorded_probe(self):
        rows = json.loads((Path(__file__).parent / 'recorded_results.json').read_text(encoding='utf-8'))
        self.assertEqual(len(rows), 5)
        for row in rows:
            v = row['version'].lstrip('v')
            for end, name in PROBE_NAMES.items():
                live = row['cases'][name]
                model = request(v, end, 'grpc')
                with self.subTest(version=v, end=end):
                    self.assertEqual(live['ok'], model['permitted'])
                    if live['ok']:
                        self.assertEqual(live['keys'], model['keys'])
            self.assertNotEqual(row['etcdctl_get_goo_as_reader']['exit_code'], 0)

    def test_bypass_only_before_the_fix(self):
        for v in VERSIONS:
            for transport in ('grpc', 'inprocess', 'client'):
                r = request(v, 'empty', transport)
                exposed = v not in FIXED and (transport == 'inprocess' or (transport == 'grpc' and not v.startswith('3.7')))
                with self.subTest(v=v, transport=transport):
                    self.assertEqual(bool(r['beyond_grant']), exposed)

    def test_auth_and_store_agree_after_the_fix(self):
        grants = [(b'foo', None), (b'foo', b'fop'), (b'foo', b''), (b'goo', None)]
        for v in FIXED:
            for end in ENDS:
                for transport in ('grpc', 'inprocess', 'client'):
                    for g in grants:
                        r = request(v, end, transport, grant=g)
                        with self.subTest(v=v, end=end, transport=transport, grant=g):
                            self.assertEqual(r['beyond_grant'], [])

    def test_open_grant_reads_everything_from_key(self):
        r = request('3.6.18', 'zero', grant=(b'foo', b''))
        self.assertEqual(r['keys'], KEYS)


if __name__ == '__main__':
    unittest.main()
