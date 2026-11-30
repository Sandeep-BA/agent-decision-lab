"""Expected outcomes of the prefix-cache trap model. Author: Sandeep Belgavi."""
import json, subprocess, sys, unittest
from pathlib import Path
from model import run, run_preset, BASE, capacities, validate

HERE = Path(__file__).resolve().parent


class PrefixTrapTests(unittest.TestCase):
    def test_example_output_matches_expected(self):
        out = subprocess.run([sys.executable, 'example.py'], cwd=HERE, capture_output=True, text=True, check=True).stdout
        self.assertEqual(json.loads(out), json.loads((HERE / 'expected.json').read_text(encoding='utf-8')))

    def test_same_load_is_healthy_without_a_burst_and_trapped_after_one(self):
        good, bad = run_preset('steady_no_burst')['metrics'], run_preset('burst_200')['metrics']
        self.assertEqual((good['trapped'], bad['trapped']), ('no', 'yes'))
        self.assertGreater(good['last_window_hit_fraction'], 0.95)
        self.assertEqual(bad['last_window_hit_fraction'], 0)
        self.assertGreater(bad['sessions_in_system_end'], 1000)

    def test_trap_persists_long_after_the_burst_has_arrived(self):
        rows = run_preset('burst_200')['rows']
        self.assertTrue(all(r['hit_fraction'] == 0 for r in rows[4:]))

    def test_cap_from_the_start_prevents_the_trap(self):
        m = run_preset('burst_200_cap_40')['metrics']
        self.assertEqual(m['trapped'], 'no')
        self.assertGreater(m['mean_client_wait_s'], 0)

    def test_cap_engaged_inside_the_trap_rescues_it_and_a_loose_cap_does_not(self):
        self.assertEqual(run_preset('burst_200_cap_40_at_1800')['metrics']['trapped'], 'no')
        self.assertGreater(run_preset('burst_200_cap_40_at_1800')['metrics']['paused_sessions'], 0)
        self.assertEqual(run_preset('burst_200_cap_50_at_1800')['metrics']['trapped'], 'yes')

    def test_a_small_burst_is_absorbed_and_a_slightly_larger_one_is_not(self):
        self.assertEqual(run_preset('rate_04_burst_10')['metrics']['trapped'], 'no')
        self.assertEqual(run_preset('rate_04_burst_20')['metrics']['trapped'], 'yes')

    def test_capacities(self):
        hit, miss = capacities(validate(BASE))
        self.assertGreater(hit / miss, 5)
        self.assertLess(BASE['rate'], hit)

    def test_trapped_completions_exceed_the_all_miss_capacity_only_modestly(self):
        m = run_preset('burst_200')['metrics']
        self.assertLess(m['completed_sessions'] / BASE['horizon_s'], 0.5)

    def test_invalid_inputs(self):
        for bad in ({'rate': 0}, {'pool_tokens': 5000}, {'turns': 2.5}, {'cap_from_s': 9999}, {'rate': 'x'}, {'burst': 2000, 'turns': 40}):
            with self.assertRaises(ValueError, msg=str(bad)):
                run(dict(BASE, **bad))


if __name__ == '__main__':
    unittest.main()
