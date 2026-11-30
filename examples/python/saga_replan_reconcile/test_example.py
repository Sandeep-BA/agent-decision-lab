"""Tests for saga re-plan reconciliation. Author: Sandeep Belgavi."""
import json, unittest
from pathlib import Path
import example as ex

HERE = Path(__file__).resolve().parent
FX = json.loads((HERE / 'fixtures.json').read_text(encoding='utf-8'))
EXPECTED = json.loads((HERE / 'expected.json').read_text(encoding='utf-8'))
CAT = FX['catalogue']


class ReconcileTest(unittest.TestCase):
    def test_expected(self):
        for name, s in FX['scenarios'].items():
            with self.subTest(name=name):
                r = ex.reconcile(s['completed'], s['new_plan'], CAT)
                got = {'decisions': [d['decision'] for d in r['decisions']], 'schedule': [i['run'] for i in r['schedule']],
                       'escalate': r['escalate'], 'net': ex.effects(s['completed'], r['schedule'], CAT),
                       'naive_net': ex.effects(s['completed'], ex.naive(s['completed'], s['new_plan']), CAT)}
                self.assertEqual(got, EXPECTED[name])

    def test_no_intent_applied_twice(self):
        for name, s in FX['scenarios'].items():
            r = ex.reconcile(s['completed'], s['new_plan'], CAT)
            self.assertTrue(all(v <= 1 for v in ex.effects(s['completed'], r['schedule'], CAT).values()), name)

    def test_compensations_run_first_in_reverse_order(self):
        s = FX['scenarios']['replacement-to-refund']
        done = s['completed'] + [{'intent': 'credit:CASE-6204', 'step': 'issue_store_credit', 'args': {'amount': '5.00'}}]
        sched = [i['run'] for i in ex.reconcile(done, s['new_plan'], CAT)['schedule']]
        self.assertEqual(sched[:2], ['revoke_store_credit', 'release_stock'])

    def test_rejects_unknown_step_and_duplicate_intent(self):
        with self.assertRaises(ValueError):
            ex.reconcile([], [{'intent': 'x', 'step': 'drop_table', 'args': {}}], CAT)
        dup = [{'intent': 'x', 'step': 'schedule_pickup', 'args': {}}] * 2
        with self.assertRaises(ValueError):
            ex.reconcile([], dup, CAT)


if __name__ == '__main__':
    unittest.main()
