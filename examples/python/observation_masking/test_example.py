"""Tests for the context-management cost model. Author: Sandeep Belgavi."""
import unittest
import example as X


class MaskingCostTest(unittest.TestCase):
    def setUp(self):
        self.r = X.scenario()

    def test_masking_roughly_halves_input_in_this_model(self):
        self.assertEqual(self.r['relative_to_raw']['mask'], 0.503)

    def test_summary_sits_between_and_pays_a_summarizer_call(self):
        s = self.r['summary']
        self.assertEqual((s['summarizer_calls'], s['summarizer_input_tokens']), (1, 48197))
        self.assertEqual(self.r['relative_to_raw']['summary'], 0.744)

    def test_longer_run_erases_the_summary_saving(self):
        self.assertEqual(self.r['relative_to_raw']['summary_elongated_52_turns'], 0.979)

    def test_largest_context_shrinks(self):
        self.assertEqual([self.r[k]['largest_context'] for k in ('raw', 'mask', 'summary')], [101292, 35840, 69817])

    def test_window_sweep_is_monotonic(self):
        w = self.r['mask_window_sweep']
        self.assertEqual(list(w.values()), sorted(w.values()))

    def test_masking_keeps_recent_observations_whole(self):
        obs = X.observations(44)
        full = X.context_for_call(obs, 30, 'raw', 10, 21)
        masked = X.context_for_call(obs, 30, 'mask', 10, 21)
        hidden = sum(o - X.PLACEHOLDER for o in obs[:20])
        self.assertEqual(full - masked, hidden)

    def test_observations_dominate_the_raw_context(self):
        self.assertGreater(self.r['raw']['observation_share_raw_last_call'], 0.84)


if __name__ == '__main__':
    unittest.main()
