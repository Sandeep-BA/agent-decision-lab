"""Expected-outcome tests. Author: Sandeep Belgavi.

Run: python -m unittest -v
Set OPA_BIN to an opa executable to also check a real binary.
"""
import json
import os
import subprocess
import unittest

import bucket_model as m
import table

HERE = os.path.dirname(os.path.abspath(__file__))


def recorded(version):
    with open(os.path.join(HERE, f'recorded_{version}.json'), encoding='utf-8') as f:
        return {r['order']: r for r in json.load(f)['rows']}


class Model(unittest.TestCase):
    def test_permutations_collide(self):
        self.assertEqual(m.sum_hash(m.KEY), m.sum_hash(m.DECOY))

    def test_fourteen_sequences(self):
        self.assertEqual(len(list(m.sequences())), 14)

    def test_only_buggy_loses_and_only_in_two_orders(self):
        rows = m.report()
        lost = {r['order']: r['buggy_lost'] for r in rows if r['buggy_lost']}
        self.assertEqual(lost, {'key, decoy, key': ['decoy'], 'decoy, key, decoy': ['key']})
        self.assertFalse(any(r['fixed_lost'] for r in rows))

    def test_size_counter_hides_the_loss(self):
        lost, bm = m.lost_keys((m.DECOY, m.KEY, m.DECOY), fixed=False)
        self.assertEqual((lost, bm.size), ([m.KEY], 2))


class Recorded(unittest.TestCase):
    def test_old_binary_bypass(self):
        r = recorded('1.23.2')
        self.assertEqual(r['decoy, key, decoy']['deny'], [])
        self.assertEqual(r['decoy, key, decoy']['count'], 2)
        self.assertEqual(r['decoy, key, decoy']['keys_by_lookup'], [['delete', 'db']])
        self.assertEqual(r['key, decoy, key']['keys_by_lookup'], [['db', 'delete']])
        self.assertTrue(all(row['safe_deny'] for row in r.values()))

    def test_model_matches_old_binary(self):
        r = recorded('1.23.2')
        model = {row['order']: row for row in m.report()}
        for order, row in r.items():
            lookups_lost = row['count'] - len(row['keys_by_lookup'])
            self.assertEqual(lookups_lost, len(model[order]['buggy_lost']), order)

    def test_fixed_binary(self):
        for row in recorded('1.23.3').values():
            self.assertTrue(row['deny'])
            self.assertEqual(row['count'], len(row['keys_by_lookup']))

    @unittest.skipUnless(os.environ.get('OPA_BIN'), 'set OPA_BIN to run against a real binary')
    def test_live(self):
        opa = os.environ['OPA_BIN']
        ver = subprocess.run([opa, 'version'], capture_output=True, text=True,
                             check=True).stdout.splitlines()[0].split(':', 1)[1].strip()
        live = table.row(opa, 'decoy_key_decoy')
        self.assertEqual(bool(live['deny']), ver != '1.23.2')


if __name__ == '__main__':
    unittest.main()
