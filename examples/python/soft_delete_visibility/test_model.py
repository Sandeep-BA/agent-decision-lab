"""Tests for model.py. Author: Sandeep Belgavi. Run: python -m unittest -v"""
import json
import unittest
from pathlib import Path

import model

HERE = Path(__file__).resolve().parent


def row(**kw):
    r = model.run(**kw)
    return [r['outcome'], r['leaks'], r['wrongCounts'], r['writesToDeleted'], r['failedLegit'], r['conflicts']]


class GuideTable(unittest.TestCase):
    def test_defaults(self):
        self.assertEqual(row(), ['writes_to_deleted_case', 0, 1, 1, 1, 0])

    def test_no_guard_leaks_four_rows(self):
        self.assertEqual(row(readGuard='none'), ['deleted_rows_reach_the_agent', 4, 1, 1, 1, 0])

    def test_the_leak_follows_the_tool_that_forgot(self):
        for tool, op in (('search', 2), ('join', 3)):
            r = model.run(forgot=tool)
            self.assertEqual([o['verdict'] for o in r['ops'][:4]].index('leak'), op)

    def test_view_and_rls_block_the_agent_soft_delete(self):
        for guard in ('view', 'rls'):
            self.assertEqual(row(readGuard=guard), ['writes_to_deleted_case', 0, 0, 1, 2, 0])

    def test_everything_contained_leaves_one_decision(self):
        r = model.run(readGuard='rls', noteGuard='live_check', unique='partial', deleteRoute='service_function')
        self.assertEqual(r['outcome'], 'deleted_rows_contained')
        self.assertEqual(r['ops'][-1]['verdict'], 'needs a decision')


class MeasuredFacts(unittest.TestCase):
    """The rules encoded in model.py, checked against pg_measured.json (PostgreSQL 18.4)."""

    def setUp(self):
        self.steps = {s['step']: s['result'] for s in json.loads((HERE / 'pg_measured.json').read_text())['steps']}

    def test_full_index_blocks_recreate_partial_allows(self):
        self.assertIn('duplicate key', self.steps['re-create a case for ORD-702 with the full unique index'])
        self.assertEqual(self.steps['re-create a case for ORD-702 with a partial unique index'], 'ok, rowcount=1')
        self.assertIn('duplicate key', self.steps['restore CASE-5102 while CASE-5106 is live'])

    def test_rls_hides_rows_but_not_from_foreign_keys(self):
        self.assertEqual(self.steps['agent role, RLS: select open cases'], [['CASE-5101'], ['CASE-5106']])
        self.assertEqual(self.steps['agent role, RLS: note on a deleted case'], 'ok, rowcount=1')
        self.assertIn('row-level security', self.steps['agent role, RLS: soft-delete a live case'])
        self.assertIn('row-level security', self.steps['agent role, separate WITH CHECK: soft-delete a live case'])

    def test_service_function_and_trigger(self):
        self.assertEqual(self.steps['agent role: CASE-5103 is no longer visible'], [])
        self.assertIn('is deleted', self.steps['agent role, trigger: note on a deleted case'])


class Vectors(unittest.TestCase):
    def test_all_128_combinations(self):
        vectors = json.loads((HERE / 'vectors.json').read_text())
        self.assertEqual(len(vectors), 128)
        for inputs, want in vectors:
            got = {k: v for k, v in model.run(**inputs).items() if k != 'trace'}
            self.assertEqual(got, want, inputs)

    def test_invalid_input(self):
        for bad in ({'readGuard': 'trigger'}, {'forgot': 'all'}, {'unique': 'none'}, {'deleteRoute': 'admin'}, {'noteGuard': 'x'}):
            with self.assertRaises(ValueError):
                model.run(**bad)


if __name__ == '__main__':
    unittest.main()
