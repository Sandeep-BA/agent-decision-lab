"""Expected outcomes for this example. Author: Sandeep Belgavi."""
import json
import unittest

import example
from latency import SYSTEMS


class LatencyPerPoint(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = example.main()

    def test_matches_recorded_output(self):
        with open('expected.json', encoding='utf-8') as f:
            self.assertEqual(json.loads(json.dumps(self.r)), json.load(f))

    def test_frontier_matches_the_paper(self):
        # Section VI-C: BM25, Reference RAG, Gemini 3.8 Flash and the three Sol configurations.
        self.assertEqual(len(self.r['pareto_frontier']), 6)
        self.assertEqual(self.r['pareto_frontier'][:2], ['Naive BM25 RAG', 'Reference RAG'])
        self.assertNotIn('GPT-5.6 Luna (Codex CLI)', self.r['pareto_frontier'])

    def test_step_gains_match_the_paper(self):
        gains = [s['points'] for s in self.r['frontier_steps'][1:]]
        self.assertEqual(gains, [1.9, 2.89, 2.89, 1.98])

    def test_last_step_costs_most_per_point(self):
        ms = [s['ms_per_point'] for s in self.r['frontier_steps']]
        self.assertEqual(max(ms), ms[-1])
        self.assertEqual(ms[-1], 222.2)

    def test_budget_changes_the_answer(self):
        self.assertEqual(self.r['best_within_budget']['1.00s'], 'GPT-6 Sol (Codex CLI)')
        self.assertEqual(self.r['best_within_budget']['0.40s'], 'Reference RAG')

    def test_fresh_questions_pick_a_better_checkpoint_than_rechecked_ones(self):
        c = self.r['checkpoint_choice']
        self.assertGreater(c['best_on_fresh_questions']['true_score'], c['best_on_rechecked_questions']['true_score'])
        self.assertGreater(c['best_on_rechecked_questions']['true_score'], c['frozen_at_deadline']['true_score'])

    def test_every_derived_latency_is_marked(self):
        self.assertEqual(sum(v[2].startswith('derived') for v in SYSTEMS.values()), 3)


if __name__ == '__main__':
    unittest.main()
