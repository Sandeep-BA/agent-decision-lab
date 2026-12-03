"""Tests for the retention model: presets match expected.json and the article's numbers. Author: Sandeep Belgavi."""
import json, unittest
from pathlib import Path
import model as M

EXPECTED = json.loads((Path(__file__).resolve().parent / 'expected.json').read_text(encoding='utf-8'))


def metrics(name, **over):
    p = M.preset(name)
    p.update(over)
    return M.choose(p)['metrics']


class Retention(unittest.TestCase):
    def test_presets_match_expected(self):
        self.assertEqual(EXPECTED['model_version'], M.VERSION)
        for name in M.PRESETS:
            self.assertEqual(metrics(name), EXPECTED['presets'][name], name)

    def test_target_only_erases_retention(self):
        m = metrics('target_only_no_mix')
        self.assertEqual((m['chosen_step'], m['chosen_target'], m['chosen_retention'], m['retention_drop']), (525, 45.6, 4.4, 42.6))

    def test_safe_rules_refuse_every_trained_checkpoint_without_mix(self):
        self.assertEqual(metrics('guarded_no_mix')['chosen_step'], 0)
        self.assertEqual(metrics('early_stop_no_mix')['chosen_step'], 0)

    def test_retention_data_protects_the_neighbouring_skill(self):
        self.assertEqual(metrics('mixed_retention_data')['chosen_retention'], 46.4)
        m = metrics('small_mix')
        self.assertEqual((m['chosen_step'], m['chosen_target'], m['chosen_retention'], m['target_only_retention']), (50, 37.4, 45.1, 25.4))

    def test_slow_forgetting_is_just_over_tolerance(self):
        m = metrics('slow_forgetting')
        self.assertEqual((m['chosen_step'], m['retention_drop'], m['violates_tolerance']), (575, 2.2, 'yes'))

    def test_every_control_changes_the_result(self):
        base = metrics('small_mix')
        for k, v in (('rule', 'target_only'), ('steps', 400), ('eval_every', 50), ('target_base', 10), ('target_ceiling', 60),
                     ('half_steps', 40), ('retention_base', 60), ('mix_pct', 20), ('forget_onset', 100),
                     ('forget_per_100', 4), ('noise', 3), ('tolerance', 6), ('seed', 7)):
            self.assertNotEqual(metrics('small_mix', **{k: v}), base, k)

    def test_invalid_input_is_rejected(self):
        p = M.preset('small_mix')
        p['eval_every'] = 0
        with self.assertRaises(ValueError):
            M.choose(p)


if __name__ == '__main__':
    unittest.main()
