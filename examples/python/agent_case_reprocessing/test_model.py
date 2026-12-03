"""Tests for the reprocessing model: presets match expected.json and the article's numbers. Author: Sandeep Belgavi."""
import json, unittest
from pathlib import Path
import model as M

EXPECTED = json.loads((Path(__file__).resolve().parent / 'expected.json').read_text(encoding='utf-8'))


def metrics(name, **over):
    p = M.preset(name)
    p.update(over)
    return M.reprocess(p)['metrics']


class Reprocess(unittest.TestCase):
    def test_presets_match_expected(self):
        self.assertEqual(EXPECTED['model_version'], M.VERSION)
        for name in M.PRESETS:
            self.assertEqual(metrics(name), EXPECTED['presets'][name], name)

    def test_report_first_diff(self):
        m = metrics('report_first')
        self.assertEqual((m['changed'], m['fixes'], m['regressions']), (25, 17, 8))
        self.assertEqual((m['v1_accuracy_pct'], m['v2_accuracy_pct']), (87.5, 92.0))
        self.assertEqual((m['review_queue'], m['effects_executed']), (25, 0))

    def test_unpinned_inputs_add_drift(self):
        m = metrics('unpinned_inputs')
        self.assertEqual((m['changed'], m['drift_diffs'], m['v2_accuracy_pct']), (40, 16, 84.0))

    def test_naive_replay_repeats_effects_and_keyed_effects_do_not(self):
        n, k = metrics('naive_replay'), metrics('keyed_effects')
        self.assertEqual((n['effects_executed'], n['repeated_effects'], n['wrong_effects_applied']), (200, 175, 8))
        self.assertEqual((k['effects_executed'], k['repeated_effects'], k['compensations_queued']), (25, 0, 25))

    def test_pinning_matters_before_effects(self):
        self.assertEqual(metrics('keyed_effects_unpinned')['wrong_effects_applied'], 24)

    def test_drift_is_invisible_when_inputs_are_pinned(self):
        self.assertEqual(metrics('report_first', drift_pct=100), metrics('report_first'))

    def test_every_control_changes_the_result(self):
        base = metrics('report_first')
        for k, v in (('cases', 120), ('v1_error_pct', 30), ('fix_pct', 40), ('regress_pct', 10),
                     ('pinned', 'no'), ('policy', 'naive_replay'), ('seed', 7)):
            self.assertNotEqual(metrics('report_first', **{k: v}), base, k)

    def test_invalid_input_is_rejected(self):
        p = M.preset('report_first')
        p['cases'] = 0
        with self.assertRaises(ValueError):
            M.reprocess(p)


if __name__ == '__main__':
    unittest.main()
