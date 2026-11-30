"""Tests for the lock-order model, checked against the PostgreSQL 18.4 recording. Author: Sandeep Belgavi."""
import json, unittest
from pathlib import Path
import model

HERE = Path(__file__).parent


class LockOrderTests(unittest.TestCase):
    def m(self, name):
        return model.run_preset(name)['metrics']

    def test_opposite_order_aborts_the_first_waiter_after_the_timeout(self):
        r = model.run_preset('opposite_order')
        self.assertEqual([x['outcome'] for x in r['rows']], ['aborted', 'committed'])
        abort = next(t for t in r['trace'] if t['event'].startswith('deadlock'))
        self.assertEqual(abort['t_ms'], 300 + 1000, 'T1 began waiting at 300 ms')

    def test_shorter_timeout_detects_sooner(self):
        self.assertEqual(self.m('opposite_order_200ms')['finished_ms'], 500)

    def test_sorting_removes_the_cycle(self):
        self.assertEqual(self.m('sorted_keys')['deadlock_aborts'], 0)
        self.assertEqual(self.m('four_batches_sorted')['deadlock_aborts'], 0)
        self.assertGreater(self.m('four_batches_unsorted')['deadlock_aborts'], 0)

    def test_retry_commits_both(self):
        self.assertEqual(self.m('retry_after_abort')['committed'], 2)

    def test_check_without_cycle_is_not_repeated(self):
        r = model.run_preset('timer_before_cycle')
        self.assertEqual([x['outcome'] for x in r['rows']], ['committed', 'aborted'], 'the later waiter closes the cycle and finds it')

    def test_validation(self):
        bad = dict(model.PRESETS['opposite_order'], txns=[{'name': 'T1', 'start_ms': 0, 'keys': [1, 1]}])
        with self.assertRaises(ValueError):
            model.run(bad)

    def test_recording_agrees_with_model_shape(self):
        rec = json.loads((HERE / 'recorded_pg18.json').read_text(encoding='utf-8'))
        cases = {c['case']: c for c in rec['cases']}
        self.assertEqual(rec['server_version'], '18.4')
        for name, timeout in (('opposite_order_1000ms', 1000), ('opposite_order_200ms', 200)):
            t1, t2 = cases[name]['T1'], cases[name]['T2']
            self.assertEqual((t1['outcome'], t1['sqlstate'], t2['outcome']), ('aborted', '40P01', 'committed'))
            waited_from = t1['events'][0]['end_s'] + 0.3
            self.assertAlmostEqual(t1['abort_s'] - waited_from, timeout / 1000, delta=0.15)
        self.assertEqual([cases['sorted_for_update'][s]['outcome'] for s in ('T1', 'T2')], ['committed', 'committed'])
        self.assertEqual(cases['one_statement_each_index_vs_seqscan']['T1']['outcome'], 'aborted')
        self.assertEqual([cases['one_statement_each_locked_in_id_order_first'][s]['outcome'] for s in ('T1', 'T2')], ['committed', 'committed'])

    def test_matches_expected(self):
        e = json.loads((HERE / 'expected.json').read_text(encoding='utf-8'))
        self.assertEqual({n: model.run_preset(n)['metrics'] for n in model.PRESETS}, e)


if __name__ == '__main__':
    unittest.main()
