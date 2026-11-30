"""Tests for the tool name check. Author: Sandeep Belgavi. Standard library only."""
import json
import sys
import unittest
from pathlib import Path

import names

HERE = Path(__file__).resolve().parent


class Names(unittest.TestCase):
    def test_builtin_names_are_refused(self):
        for n in ('list', 'open', 'dict', 'len', 'input', 'print'):
            self.assertTrue(names.problems(n), n)

    def test_ordinary_tool_names_pass(self):
        for n in ('fetch', 'lookup_order', 'shop_list'):
            self.assertEqual(names.problems(n), [], n)

    def test_soft_keywords_stay_legal_and_hard_keywords_are_refused(self):
        for n in ('match', 'case'):
            self.assertEqual(names.problems(n), [], n)
        self.assertEqual(names.problems('class'), ['a Python keyword'])

    def test_non_identifier_and_duplicate(self):
        r = names.check(['refund-status', 'fetch', 'fetch'])
        self.assertIn('refund-status', r)
        self.assertEqual(r['fetch'], ['registered 2 times'])

    def test_prefix_clears_builtin_collisions(self):
        mapping, after = names.prefixed(['list', 'open', 'fetch'], 'shop')
        self.assertEqual(after, {})
        self.assertEqual(mapping['list'], 'shop_list')

    def test_recorded_resolution_orders(self):
        rec = json.loads((HERE / 'recorded-pydantic-monty-1.6.0.json').read_text(encoding='utf-8'))
        by_code = {r['code']: r for r in rec['monty']}
        self.assertEqual((by_code['list()']['result'], by_code['list()']['host_calls']), ('[]', []))
        self.assertEqual(by_code['fetch()']['host_calls'], ['fetch'])
        self.assertEqual(rec['cpython']['host_calls'], ['list'])

    def test_cpython_globals_shadow_builtins(self):
        called = []
        ns = {'list': lambda: called.append('tool') or ['CASE-4101']}
        self.assertEqual(eval('list()', ns), ['CASE-4101'])
        self.assertEqual(called, ['tool'])

    @unittest.skipUnless(sys.version_info[:2] == (3, 13), 'expected.json was produced on CPython 3.13; dir(builtins) differs by version')
    def test_example_output_is_pinned(self):
        self.assertEqual(names.build(), json.loads((HERE / 'expected.json').read_text(encoding='utf-8')))


if __name__ == '__main__':
    unittest.main()
