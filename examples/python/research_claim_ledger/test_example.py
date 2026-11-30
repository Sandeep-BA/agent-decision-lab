"""Tests for the claim ledger. Author: Sandeep Belgavi. Standard library only."""
import json
import unittest
from pathlib import Path

import ledger as g

HERE = Path(__file__).resolve().parent


class Ledger(unittest.TestCase):
    def test_example_output_is_pinned(self):
        self.assertEqual(g.build(), json.loads((HERE / 'expected.json').read_text(encoding='utf-8')))

    def test_a_narrative_never_closes_an_objection(self):
        L = g.returns_analysis()
        self.assertFalse(g.resolve(L, 'O1', 'narrative', 'a longer, more confident explanation', 'tanishka'))
        self.assertIsNone(L['objections']['O1']['resolution'])
        self.assertEqual(g.status(L)['C3']['status'], 'candidate')

    def test_a_narrative_never_closes_a_check(self):
        L = g.returns_analysis()
        self.assertFalse(g.close_check(L, 'K3', 'narrative', 'prices only changed on 3 titles', 'assistant'))
        self.assertIsNone(L['checks']['K3']['closed_by'])

    def test_a_model_cannot_sign_off(self):
        L = g.returns_analysis()
        self.assertFalse(g.resolve(L, 'O1', 'reviewer_signoff', 'looks fine', 'assistant'))

    def test_evidence_closes_and_status_follows_dependencies(self):
        L = g.returns_analysis()
        self.assertEqual(g.status(L)['C2']['status'], 'supported')
        self.assertTrue(g.close_check(L, 'K3', 'independent_derivation', 'price-change titles excluded: fall persists', 'geetha'))
        self.assertEqual(g.status(L)['C3']['status'], 'candidate')   # O1 is still open
        self.assertTrue(g.resolve(L, 'O1', 'rerun', 'rerun excluding delayed parcels: 11.6 percent', 'jenya'))
        self.assertEqual(g.status(L)['C3']['status'], 'supported')

    def test_a_reopened_dependency_demotes_the_dependants(self):
        L = g.returns_analysis()
        g.object_to(L, 'O3', 'C1', 'geetha', 'the September export double-counts exchanges')
        st = g.status(L)
        self.assertEqual(st['C1']['status'], 'candidate')
        self.assertIn('depends on C1, which is not supported', st['C2']['reasons'])

    def test_unknown_contributors_and_claims_are_refused(self):
        L = g.new_ledger()
        with self.assertRaises(g.LedgerError):
            g.add_claim(L, 'C1', 'x', ['nobody'])
        g.add_contributor(L, 'tanishka', 'person', 'analyst')
        with self.assertRaises(g.LedgerError):
            g.add_claim(L, 'C2', 'y', ['tanishka'], depends_on=['C9'])


if __name__ == '__main__':
    unittest.main()
