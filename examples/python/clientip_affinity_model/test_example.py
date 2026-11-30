"""Tests for the ClientIP affinity model. Author: Sandeep Belgavi."""
import json, unittest
from pathlib import Path
import example as ex

EXPECTED = json.loads((Path(__file__).resolve().parent / 'expected.json').read_text(encoding='utf-8'))
PODS = ['p0', 'p1', 'p2']


class AffinityTest(unittest.TestCase):
    def test_expected(self):
        self.assertEqual(ex.main(), EXPECTED)

    def test_two_proxies_leave_pods_idle(self):
        self.assertEqual(EXPECTED['behind-ingress']['distinct_keys'], 2)
        self.assertGreaterEqual(EXPECTED['behind-ingress']['idle_endpoints'], 2)

    def test_state_is_per_node(self):
        r = ex.simulate(PODS, 10800, [(0, 'n1', '1.1.1.1'), (1, 'n1', '1.1.1.1'), (2, 'n2', '1.1.1.1')])
        same_node = ex.simulate(PODS, 10800, [(0, 'n1', '1.1.1.1'), (1, 'n1', '1.1.1.1'), (2, 'n1', '1.1.1.1')])
        self.assertEqual(same_node['sources_on_several_pods'], 0)
        self.assertIn(r['sources_on_several_pods'], (0, 1))  # n2 picks independently; may or may not match

    def test_timeout_is_sliding(self):
        conns = [(t, 'n1', '1.1.1.1') for t in range(0, 20000, 3000)]  # every 50 minutes for ~5.5 hours
        self.assertEqual(ex.simulate(PODS, 3600, conns)['repicks_after_expiry'], 0)
        self.assertGreater(ex.simulate(PODS, 2999, conns)['repicks_after_expiry'], 0)

    def test_no_affinity_spread_without_repeat_keys(self):
        many = ex.simulate(PODS, 10800, [(0, 'n1', f'10.0.0.{k}') for k in range(60)])
        self.assertEqual(many['idle_endpoints'], 0)
        self.assertEqual(many['distinct_keys'], 60)

    def test_timeout_bounds(self):
        for bad in (0, 86401):
            with self.assertRaises(ValueError):
                ex.simulate(PODS, bad, [(0, 'n', 's')])


if __name__ == '__main__':
    unittest.main()
