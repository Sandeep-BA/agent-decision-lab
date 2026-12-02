"""Expected outcomes for this example. Author: Sandeep Belgavi."""
import json
import subprocess
import sys
import unittest

import example
from cells import exact, place


class CellsAndShuffleSharding(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = example.main()

    def test_matches_recorded_output(self):
        with open('expected.json', encoding='utf-8') as f:
            self.assertEqual(json.loads(json.dumps(self.r)), json.load(f))

    def test_shared_pool_takes_everyone_down(self):
        self.assertEqual(self.r['shared_pool']['one_poison_tenant']['down'], 999)

    def test_cells_bound_the_blast_to_one_cell(self):
        one = self.r['four_cells']['one_poison_tenant']
        self.assertEqual((one['down'], one['untouched']), (249, 750))

    def test_shuffle_sharding_leaves_few_tenants_fully_down(self):
        one = self.r['shuffle_shard_k2']['one_poison_tenant']
        self.assertEqual((one['down'], one['degraded'], one['workers_down']), (4, 244, 2))
        self.assertEqual(self.r['shuffle_shard_k2']['exact']['distinct_shards_per_cell'], 120)

    def test_second_poison_tenant_grows_the_full_outage_more_than_linearly(self):
        s = self.r['shuffle_shard_k2']
        self.assertGreater(s['two_poison_tenants']['down'], 2 * s['one_poison_tenant']['down'])

    def test_exact_probabilities(self):
        e = exact(16, 2)
        self.assertAlmostEqual(e['p_down'], 1 / 120)
        self.assertAlmostEqual(e['p_degraded'], 28 / 120)
        self.assertAlmostEqual(exact(8, 2, cells=2)['p_down'], 1 / 56)

    def test_placement_is_the_same_in_a_new_process(self):
        code = 'from cells import place; print(place("T-0042", 1, 16, 2))'
        other = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True, check=True).stdout.strip()
        self.assertEqual(other, str(place('T-0042', 1, 16, 2)))

    def test_lab_model_presets(self):
        import model
        m = {k: model.run_preset(k)['metrics'] for k in model.PRESETS}
        self.assertEqual(m['shared_pool']['down'], m['shared_pool']['other_tenants'])
        self.assertEqual((m['shuffle_k2']['pct_requests_failing'], m['no_retry_inside_shard']['pct_requests_failing']), (0.8, 13.11))
        self.assertEqual(m['shuffle_k2']['exact_pct_down_one_poison'], 0.83)
        with self.assertRaises(ValueError):
            model.run(dict(model.BASE, shard_size=17))


if __name__ == '__main__':
    unittest.main()
