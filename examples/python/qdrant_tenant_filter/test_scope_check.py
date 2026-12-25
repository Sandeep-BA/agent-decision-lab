"""Tests for the Qdrant tenant scope check. Author: Sandeep Belgavi."""
import json
import unittest
from pathlib import Path

from scope_check import caller_scoped, server_accepts

HERE = Path(__file__).resolve().parent
KEYS = {'store_id'}
T = {'key': 'store_id', 'match': {'value': 'store-geetha'}}
FILTERS = {
    'query, no filter': None,
    'query, must match value': {'must': [T]},
    'query, must match any': {'must': [{'key': 'store_id', 'match': {'any': ['store-geetha', 'store-jenya']}}]},
    'query, should only': {'should': [T]},
    'query, must nested filter': {'must': [{'must': [T]}]},
    'query, must_not other tenant': {'must_not': [{'key': 'store_id', 'match': {'value': 'store-jenya'}}]},
    'query, must on non-tenant key': {'must': [{'key': 'case', 'match': {'value': 'CASE-1201'}}]},
    'query, tenant only in prefetch': None,
    'scroll, no filter': None,
    'scroll, tenant': {'must': [T]},
    'count, no filter': None,
    'facet, no filter': None,
}


class ScopeCheckTest(unittest.TestCase):
    def test_matches_the_measured_server_decisions(self):
        measured = json.loads((HERE / 'measured.json').read_text(encoding='utf-8'))
        for name, flt in FILTERS.items():
            self.assertEqual(server_accepts(flt, KEYS), measured[name][0] == 200, name)

    def test_unchecked_operations_were_accepted(self):
        measured = json.loads((HERE / 'measured.json').read_text(encoding='utf-8'))
        self.assertEqual(measured['retrieve by id'][0], 200)
        self.assertEqual(measured['delete by filter (non-tenant)'][0], 200)

    def test_the_server_accepts_a_filter_naming_every_tenant(self):
        f = FILTERS['query, must match any']
        self.assertTrue(server_accepts(f, KEYS))
        self.assertFalse(caller_scoped(f, KEYS, 'store-geetha'))

    def test_wrong_tenant_passes_the_server_but_not_the_caller_check(self):
        f = {'must': [{'key': 'store_id', 'match': {'value': 'store-jenya'}}]}
        self.assertTrue(server_accepts(f, KEYS))
        self.assertFalse(caller_scoped(f, KEYS, 'store-geetha'))

    def test_extra_probe_results(self):
        text = (HERE / 'measured_extra.txt').read_text(encoding='utf-8')
        self.assertIn('no is_tenant index, no filter -> 200 1', text)
        self.assertIn('strict enabled=false, no filter -> 200 3', text)


if __name__ == '__main__':
    unittest.main()
