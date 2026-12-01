"""Checks the recorded PostgreSQL 18.4 matrix; reruns the probe live when PG_DSN is set. Author: Sandeep Belgavi."""
import json
import os
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
EXPECT = {  # scenario: (not deferrable, deferrable initially immediate, deferrable initially deferred); None = committed
    'shift_down_one_statement': ('23505', None, None),
    'swap_one_statement': ('23505', None, None),
    'swap_two_statements': ('23505', '23505', None),
    'swap_two_statements_set_constraints_deferred': ('42809', None, None),
    'close_gap_after_delete': (None, None, None),
    'close_gap_heap_order_seq_scan': ('23505', None, None),
    'duplicate_left_at_commit': ('23505', '23505', '23505'),
    'negative_offset_two_steps': (None, None, None),
    'insert_on_conflict_arbiter': (None, '55000', '55000'),
    'foreign_key_to_the_constraint': (None, '55000', '55000'),
}
MODES = ('not_deferrable', 'deferrable_initially_immediate', 'deferrable_initially_deferred')


def outcome(r):
    err = next((s for s in r['steps'] if s['result'] == 'error'), None)
    return err['sqlstate'] if err else None


class Matrix:
    def check(self, data):
        for name, codes in EXPECT.items():
            for mode, code in zip(MODES, codes):
                self.assertEqual(outcome(data['results'][mode][name]), code, (mode, name))
        deferred = data['results']['deferrable_initially_deferred']
        self.assertEqual(deferred['duplicate_left_at_commit']['steps'][-1]['sql'], 'COMMIT')
        self.assertEqual(deferred['duplicate_left_at_commit']['steps'][-1]['result'], 'error')
        self.assertEqual(deferred['swap_two_statements']['final_order'], [[3, 1], [2, 2], [1, 3], [4, 4], [5, 5]])
        self.assertEqual(data['results']['not_deferrable']['negative_offset_two_steps']['final_order'],
                         [[1, 2], [2, 3], [3, 4], [4, 5], [5, 6]])


class RecordedTest(unittest.TestCase, Matrix):
    def test_recorded_matrix(self):
        with open(os.path.join(HERE, 'recorded-postgresql-18.4.json'), encoding='utf-8') as f:
            data = json.load(f)
        self.assertTrue(data['server_version'].startswith('18.'))
        self.check(data)


@unittest.skipUnless(os.environ.get('PG_DSN'), 'set PG_DSN to a scratch database to rerun the probe')
class LiveTest(unittest.TestCase, Matrix):
    def test_live_matrix(self):
        import probe
        self.check(probe.run(os.environ['PG_DSN']))


if __name__ == '__main__':
    unittest.main()
