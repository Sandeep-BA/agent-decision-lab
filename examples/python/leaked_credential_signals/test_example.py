"""Tests for the leaked-credential sign-in rules. Author: Sandeep Belgavi."""
import json, unittest
from pathlib import Path
import example, signals


class SignalTests(unittest.TestCase):
    def setUp(self):
        self.found = signals.findings(example.morning())

    def rule(self, name):
        return [f for f in self.found if f['rule'] == name]

    def test_failure_then_success(self):
        hits = self.rule('secret_failure_then_success')
        self.assertEqual([(h['app'], h['same_ip']) for h in hits], [('report-export', True), ('order-sync', False)])

    def test_stale_secret_alone_is_not_a_finding(self):
        self.assertNotIn('returns-bot', [f.get('app') for f in self.found])

    def test_one_address_many_apps(self):
        self.assertEqual(self.rule('one_address_many_apps')[0]['apps'], ['helpdesk-sync', 'order-sync', 'report-export'])

    def test_fan_out_window(self):
        self.assertEqual([f['app'] for f in self.rule('resource_fan_out')], ['report-export'])
        self.assertEqual(signals.resource_fan_out(example.morning(), window_s=120), [])

    def test_exposure_outlives_removal(self):
        self.assertEqual(signals.exposure_end(70 * 60, 64 * 60), 64 * 60 + 90 * 60)
        self.assertEqual(signals.exposure_end(200 * 60, 64 * 60), 200 * 60)

    def test_matches_expected(self):
        e = json.loads(Path(__file__).with_name('expected.json').read_text(encoding='utf-8'))
        self.assertEqual(json.loads(json.dumps(self.found)), e['findings'])


if __name__ == '__main__':
    unittest.main()
