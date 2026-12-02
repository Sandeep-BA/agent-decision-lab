"""Expected outcomes for this example. Author: Sandeep Belgavi."""
import json
import unittest

import example
import model


def run(**over):
    p = dict(model.BASE)
    p.update(over)
    return model.run(p)


class Jitter(unittest.TestCase):
    def test_matches_recorded_output(self):
        with open('expected.json', encoding='utf-8') as f:
            self.assertEqual(json.loads(json.dumps(example.main())), json.load(f))

    def peaks(self, name):
        m = model.run_preset(name)['metrics']
        return (m['worst_peak_per_s'], m['best_hour_peak_per_s'], m['seconds_over_capacity'], m['max_start_delay_s'])

    def test_no_jitter_sends_the_whole_fleet_in_one_second(self):
        self.assertEqual(self.peaks('no_jitter'), (400, 400, 30, 0))

    def test_clock_skew_shorter_than_the_run_does_not_spread_the_load(self):
        self.assertEqual(self.peaks('no_jitter_skew_5s'), (400, 400, 54, 4))

    def test_random_jitter_changes_the_peak_every_hour(self):
        m = model.run_preset('random_each_run')['metrics']
        self.assertEqual((m['worst_peak_per_s'], m['best_hour_peak_per_s'], m['seconds_over_capacity']), (16, 13, 0))

    def test_hash_offset_gives_the_same_peak_every_hour(self):
        self.assertEqual(self.peaks('hash_offset'), (12, 12, 0, 298))
        rows = model.run_preset('hash_offset')['rows']
        self.assertEqual({r['peak_second'] for r in rows}, {rows[0]['peak_second']})

    def test_slotted_reaches_the_even_spread_bound(self):
        m = model.run_preset('slotted')['metrics']
        self.assertEqual((m['worst_peak_per_s'], m['even_spread_peak_per_s']), (7, 7))

    def test_window_too_short_or_jobs_too_long_still_exceed_capacity(self):
        self.assertEqual(self.peaks('hash_offset_short_window')[:3], (78, 78, 162))
        m = model.run_preset('hash_offset_long_jobs')['metrics']
        self.assertGreater(m['even_spread_peak_per_s'], model.BASE['capacity_per_s'])

    def test_no_strategy_beats_the_even_spread_bound(self):
        for strategy in model.STRATEGIES:
            for seed in range(20):
                m = run(strategy=strategy, seed=seed, instances=97, window_s=120)['metrics']
                self.assertGreaterEqual(m['worst_peak_per_s'], m['even_spread_peak_per_s'])

    def test_fnv1a_reference_values(self):
        self.assertEqual(model.fnv1a(''), 2166136261)
        self.assertEqual(model.fnv1a('a'), 0xE40C292C)

    def test_invalid_input_rejected(self):
        with self.assertRaises(ValueError):
            run(strategy='cron')
        with self.assertRaises(ValueError):
            run(instances=0)


if __name__ == '__main__':
    unittest.main()
