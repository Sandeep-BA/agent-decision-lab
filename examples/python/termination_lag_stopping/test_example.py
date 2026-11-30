"""Expected outcomes of the termination lag model. Author: Sandeep Belgavi."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

import model

HERE = Path(__file__).resolve().parent
m = lambda name, **kw: model.run(dict(model.PRESETS[name], **kw))['metrics']


class TerminationLagTests(unittest.TestCase):
    def test_baseline_shape(self):
        r = m('agent_stop_only')
        self.assertEqual((r['runs_reaching_a_correct_patch'], r['first_edit_already_correct_pct'], r['solved_at_agent_stop']), (221, 69.7, 208))
        self.assertEqual((r['median_termination_lag_steps'], r['median_normalized_lag_pct'], r['reached_correct_but_submitted_broken']), (20, 55.0, 13))

    def test_two_quiet_passes_save_steps_without_losing_solved_runs(self):
        r = m('two_quiet_passes')
        self.assertEqual((r['solved_with_rule'], r['steps_saved_pct'], r['solved_runs_lost'], r['unsolved_runs_rescued']), (218, 24.2, 0, 10))

    def test_first_pass_saves_more_but_loses_runs(self):
        self.assertEqual(m('first_own_pass')['solved_runs_lost'], 11)
        self.assertEqual(m('first_pass_leaky_tests')['solved_runs_lost'], 37)

    def test_keep_snapshot_recovers_broken_runs_without_saving_steps(self):
        r = m('keep_last_passing_snapshot')
        self.assertEqual((r['solved_with_rule'], r['steps_saved_pct']), (214, 0))

    def test_perfect_own_tests_make_first_pass_lossless(self):
        r = m('first_own_pass', false_pass=0, own_sensitivity=1)
        self.assertEqual(r['solved_runs_lost'], 0)

    def test_no_edits_after_the_fix_means_nothing_breaks(self):
        self.assertEqual(m('agent_stop_only', edit_share=0)['reached_correct_but_submitted_broken'], 0)

    def test_rows_compare_all_rules_on_the_same_runs(self):
        rows = model.run_preset('two_quiet_passes')['rows']
        self.assertEqual([r['rule'] for r in rows], ['agent', 'first_pass', 'k_passes (k=2)'])
        self.assertEqual(rows[0]['steps_saved_pct'], 0)

    def test_invalid_inputs(self):
        for bad in ({'runs': 19}, {'k': 6}, {'edit_share': 0.5}, {'rule': 'oracle'}, {'budget': 300}, {'false_pass': -0.1}, {'lag_mean': 2.5}):
            with self.assertRaises(ValueError):
                model.run(dict(model.PRESETS['two_quiet_passes'], **bad))

    def test_example_prints_expected(self):
        out = subprocess.run([sys.executable, 'example.py'], cwd=HERE, capture_output=True, text=True, check=True).stdout
        self.assertEqual(json.loads(out), json.loads((HERE / 'expected.json').read_text(encoding='utf-8')))


if __name__ == '__main__':
    unittest.main()
