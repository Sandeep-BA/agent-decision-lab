"""Deterministic simulation tests for the agent refund step. Author: Sandeep Belgavi."""
import json
import unittest
from pathlib import Path

import sim


class SimulationTests(unittest.TestCase):
    def test_recorded_output(self):
        recorded = json.loads(Path(__file__).with_name('expected_output.json').read_text(encoding='utf-8'))
        self.assertEqual(recorded['unfixed'], sim.survey())
        self.assertEqual(recorded['fixed'], sim.survey(fixed=True))

    def test_same_seed_same_trace(self):
        self.assertEqual(sim.simulate(10)['trace'], sim.simulate(10)['trace'])

    def test_seed_10_is_a_tie_between_answer_and_timeout(self):
        r = sim.simulate(10)
        self.assertEqual(r['violations'], ['CASE-6101'])
        self.assertIn('t= 32s CASE-6101 attempt 1 timed out, retrying', r['trace'])
        self.assertIn('t= 32s CASE-6101 attempt 1: refund issued', r['trace'])

    def test_fix_holds_the_invariant_on_every_seed(self):
        for seed in range(1000):
            self.assertEqual(sim.simulate(seed, fixed=True)['violations'], [], seed)

    def test_fixed_run_discards_the_late_answer(self):
        trace = sim.simulate(4, fixed=True)['trace']
        self.assertTrue(any('late answer from attempt 1 discarded' in t or 'duplicate key' in t for t in trace))


if __name__ == '__main__':
    unittest.main()
