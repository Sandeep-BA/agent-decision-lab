"""Tests for the skill acceptance model. Author: Sandeep Belgavi."""
import json, subprocess, sys, unittest
from pathlib import Path
import model

HERE = Path(__file__).resolve().parent


def m(name, **over):
    return model.run(dict(model.PRESETS[name], **over))['metrics']


class SkillTests(unittest.TestCase):
    def test_example_output_matches_expected(self):
        out = subprocess.run([sys.executable, 'example.py'], cwd=HERE, capture_output=True, text=True, check=True).stdout
        self.assertEqual(json.loads(out), json.loads((HERE / 'expected.json').read_text(encoding='utf-8')))

    def test_rng_matches_the_reference_sequence(self):
        r = model.rng(1)
        self.assertEqual([round(r(), 10) for _ in range(3)], [0.6270739406, 0.0027357212, 0.52744704])

    def test_boundary_cases_catch_a_shifted_threshold_every_time(self):
        for name in ('window_3_boundary_13', 'restock_2_boundary_13'):
            self.assertEqual(m(name)['detection_rate'], 1.0, name)

    def test_random_traffic_suite_misses_often_when_little_traffic_changes(self):
        x = m('window_3_random_50')
        self.assertLess(x['traffic_share_changed'], 0.02)
        self.assertLess(x['detection_rate'], 0.7)
        self.assertGreater(m('window_3_random_300')['detection_rate'], 0.95)

    def test_mid_range_branch_cases_miss_boundary_changes(self):
        self.assertEqual(m('window_3_branch_5')['detection_rate'], 0.0)
        self.assertEqual(m('damage_5_branch_5')['detection_rate'], 0.0)
        self.assertEqual(m('damage_5_branch_5', suite='boundary', cases=13)['detection_rate'], 1.0)

    def test_answers_taken_from_the_skill_itself_never_disagree(self):
        self.assertEqual(m('window_3_self_reference')['detection_rate'], 0.0)

    def test_clean_skill_raises_no_alarm(self):
        self.assertEqual(m('clean_skill_random_100')['detected_trials'], 0)

    def test_invalid_inputs_are_rejected(self):
        for over in ({'shift': 0}, {'poison': 'window', 'shift': 31}, {'cases': 0}, {'trials': 1001}, {'suite': 'all'},
                     {'reference': 'model'}, {'seed': -1}, {'cases': 2.5}):
            with self.assertRaises(ValueError, msg=str(over)):
                model.run(dict(model.PRESETS['window_3_random_50'], **over))


if __name__ == '__main__':
    unittest.main()
