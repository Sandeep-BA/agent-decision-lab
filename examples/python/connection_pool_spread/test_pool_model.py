"""Expected-outcome tests for the pool model. Author: Sandeep Belgavi. Run: python -m unittest -v"""
import random, unittest
import pool_model as m


class Coverage(unittest.TestCase):
    def test_table_matches_guide(self):
        got = {(r['backends'], r['pool']): (r['expected_reached'], r['all_reached']) for r in m.table()}
        self.assertEqual(got[(3, 3)], (2.11, 0.22))
        self.assertEqual(got[(3, 6)], (2.74, 0.74))
        self.assertEqual(got[(5, 10)], (4.46, 0.52))

    def test_formula_matches_monte_carlo(self):
        rng = random.Random(5)
        trials = 20000
        hits = sum(len({rng.randrange(3) for _ in range(4)}) == 3 for _ in range(trials))
        self.assertAlmostEqual(hits / trials, m.all_reached(3, 4), delta=0.015)


class Simulation(unittest.TestCase):
    def test_single_connection_puts_everything_on_one_server(self):
        r = m.simulate(pool=1)
        self.assertEqual((r['backends_reached'], r['busiest_share_pct']), (1, 100))

    def test_default_seed(self):
        r = m.simulate()
        self.assertEqual((r['backends_reached'], r['busiest_share_pct'], r['peak_busiest_share_pct']), (2, 52, 61))

    def test_seed_spread(self):
        shares = [m.simulate(seed=s)['busiest_share_pct'] for s in range(1, 6)]
        self.assertEqual((min(shares), max(shares)), (43, 70))

    def test_watches_remain_in_flight(self):
        r = m.simulate(requests=0, watches=12)
        self.assertEqual(sum(r['final_inflight_per_backend']), 12)


if __name__ == '__main__':
    unittest.main()
