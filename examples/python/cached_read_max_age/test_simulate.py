"""Tests for simulate.py. Author: Sandeep Belgavi. Run: python -m unittest -v"""
import json
import unittest
from pathlib import Path

from simulate import POLICIES, compare, simulate

HERE = Path(__file__).parent


def row(m):
    return [m['wrong_promise'], m['missed'], m['late_refusal'], m['source_reads'], m['stale']]


class CachedReads(unittest.TestCase):
    def test_policy_table_at_the_defaults(self):
        c = compare({})
        self.assertEqual(row(c['cache']), [20, 6, 0, 271, 66])
        self.assertEqual(row(c['max_age']), [5, 0, 0, 342, 29])
        self.assertEqual(row(c['check_at_write']), [0, 6, 20, 271, 66])
        self.assertEqual(row(c['source']), [0, 0, 0, 400, 0])
        self.assertEqual({m['changes'] for m in c.values()}, {615})

    def test_ttl_sweep(self):
        got = [(simulate({'ttl': t})['wrong_promise'], simulate({'ttl': t})['source_reads']) for t in (0, 5, 15, 60)]
        self.assertEqual(got, [(0, 400), (5, 342), (20, 271), (87, 119)])

    def test_reading_the_source_never_promises_a_missing_copy(self):
        for seed in range(1, 60):
            m = simulate({'policy': 'source', 'seed': seed})
            self.assertEqual((m['wrong_promise'], m['missed'], m['stale']), (0, 0, 0))

    def test_conditional_write_turns_every_wrong_promise_into_a_refusal(self):
        for seed in range(1, 60):
            a, b = simulate({'seed': seed}), simulate({'seed': seed, 'policy': 'check_at_write'})
            self.assertEqual(b['wrong_promise'], 0)
            self.assertGreaterEqual(b['late_refusal'], a['wrong_promise'])

    def test_max_age_reads_at_least_as_often_as_the_cache(self):
        for seed in range(1, 60):
            a, b = simulate({'seed': seed}), simulate({'seed': seed, 'policy': 'max_age'})
            self.assertGreaterEqual(b['source_reads'], a['source_reads'])

    def test_vectors_shared_with_the_javascript_lab(self):
        for inp, want in json.loads((HERE / 'vectors.json').read_text(encoding='utf-8')):
            self.assertEqual(simulate(inp), want)

    def test_invalid_input(self):
        for bad in ({'books': 0}, {'ttl': -1}, {'policy': 'lru'}, {'maxAge': 1.5}, {'traceRequest': 401}):
            with self.assertRaises(ValueError):
                simulate(bad)
        self.assertEqual(len(POLICIES), 4)


if __name__ == '__main__':
    unittest.main()
