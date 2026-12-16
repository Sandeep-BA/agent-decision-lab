"""Expected-outcome tests for span_alert_model. Author: Sandeep Belgavi. Run: python -m unittest -v"""
import json
import unittest
from pathlib import Path

from span_alert_model import SCENARIOS, spanalert

HERE = Path(__file__).resolve().parent


class SpanAlertTest(unittest.TestCase):
    def test_static_baseline_pages_after_upgrade(self):
        r = spanalert({})
        self.assertEqual(r['outcome'], 'false_alerts')
        self.assertEqual(r['hoursFired'], list(range(24, 49)))
        self.assertEqual((r['falseAlerts'], r['beforeErrorSpans'], r['afterErrorSpans']), (22, 10, 70))

    def test_rolling_settles_after_window(self):
        r = spanalert({'mode': 'rolling'})
        self.assertEqual(r['hoursFired'], [24, 25, 26, 27, 36, 37])
        self.assertEqual(r['falseAlerts'], 4)

    def test_per_type_series_catch_only_the_incident(self):
        r = spanalert({'mode': 'bytype'})
        self.assertEqual((r['outcome'], r['hoursFired'], r['falseAlerts']), ('incident_caught', [36, 37], 0))

    def test_no_incident(self):
        self.assertEqual(spanalert({'incidentPerMille': 0})['falseAlerts'], 25)
        self.assertEqual(spanalert({'mode': 'bytype', 'incidentPerMille': 0})['outcome'], 'quiet')

    def test_without_upgrade_static_rule_is_blind(self):
        r = spanalert({'upgradeAt': 0})
        self.assertEqual((r['outcome'], r['afterErrorSpans']), ('incident_missed', None))

    def test_learning_window_blind_spot(self):
        self.assertEqual(spanalert({'mode': 'bytype', 'incidentAt': 26})['outcome'], 'incident_missed')
        r = spanalert({'mode': 'bytype', 'incidentAt': 26, 'baselineHours': 2})
        self.assertEqual((r['outcome'], r['detectedAt']), ('incident_caught', 26))

    def test_upgrade_changes_count_not_failure_rate(self):
        for mode in ('static', 'rolling', 'bytype'):
            r = spanalert({'mode': mode})
            self.assertEqual(r['afterErrorSpans'] - r['beforeErrorSpans'], 60, mode)

    def test_matches_recorded_expected_output(self):
        expected = json.loads((HERE / 'expected_output.json').read_text(encoding='utf-8'))
        for name, o in SCENARIOS.items():
            self.assertEqual(spanalert(o), expected[name], name)

    def test_invalid_input(self):
        for bad in ({'mode': 'p99'}, {'upgradeAt': 60}, {'baselineHours': 0}, {'turnsPerHour': 5}):
            with self.assertRaises(ValueError):
                spanalert(bad)


if __name__ == '__main__':
    unittest.main()
