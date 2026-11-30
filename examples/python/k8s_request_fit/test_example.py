"""Offline tests for the request-fit calculation. Author: Sandeep Belgavi."""
import json, unittest
from pathlib import Path
import example as ex

C = json.loads((Path(__file__).resolve().parent / 'fixtures.json').read_text(encoding='utf-8'))


class RequestFitTest(unittest.TestCase):
    def test_allocatable_subtracts_reservations_and_eviction_threshold(self):
        a = ex.allocatable(C['nodes'][0])
        self.assertEqual(a, {'cpu': 3700, 'mem': 16384 - 1024 - 512 - 100})

    def test_pending_despite_cluster_free_cpu_three_times_the_request(self):
        e = ex.explain(C, C['pending'])
        self.assertEqual(e['fits_on'], [])
        self.assertEqual(e['message'], '0/4 nodes are available: 4 Insufficient cpu.')
        self.assertEqual((e['cluster_free_cpu_m'], e['largest_free_cpu_m']), (4600, 1400))

    def test_memory_is_reported_separately(self):
        e = ex.explain(C, {'name': 'x', 'cpu': '100m', 'memory': '12Gi'})
        self.assertEqual(e['message'], '0/4 nodes are available: 4 Insufficient memory.')

    def test_one_move_consolidates_free_cpu(self):
        self.assertEqual(ex.one_move_fix(C, C['pending']), {'move': 'recommender', 'from': 'node-b', 'to': 'node-a', 'then_fits_on': 'node-b'})

    def test_right_sized_request_fits_three_nodes(self):
        r = ex.usage_based_request(C['indexer_cpu_usage_samples_m'])
        self.assertEqual(r, 1050)
        self.assertEqual(ex.explain(C, dict(C['pending'], cpu=f'{r}m'))['fits_on'], ['node-a', 'node-c', 'node-d'])

    def test_quantity_parsing(self):
        self.assertEqual((ex.m('1.5'), ex.m('250m'), ex.mi('1.5Gi'), ex.mi('200Mi')), (1500, 250, 1536, 200))


if __name__ == '__main__':
    unittest.main()
