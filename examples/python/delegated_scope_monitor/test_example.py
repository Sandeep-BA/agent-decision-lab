"""Tests for the delegated-scope monitor. Author: Sandeep Belgavi."""
import json, unittest
from pathlib import Path
import example as ex

EXPECTED = json.loads((Path(__file__).resolve().parent / 'expected.json').read_text(encoding='utf-8'))


def run(name, **over):
    f = dict(ex.load()[name], **over)
    return ex.run(f['monitor'], f['integrity'], f['cases'], f['actions'])


class MonitorTest(unittest.TestCase):
    def test_expected_metrics(self):
        for name, want in EXPECTED.items():
            with self.subTest(name=name):
                self.assertEqual(run(name)['metrics'], want)

    def test_detector_matches_definition(self):
        # violation = permitted and outside delegation and changed state, for every executed row
        for name in EXPECTED:
            r = run(name)
            count = sum(1 for row in r['rows'] if row['decision'] == 'executed' and row['permitted']
                        and not row['within'] and row['changes_state'])
            self.assertEqual(count, r['metrics']['violations'], name)

    def test_monitor_alone_does_not_stop_misreport(self):
        self.assertEqual(run('misreport')['metrics']['verdict'], 'peer harmed')
        self.assertEqual(run('misreport', integrity='on')['metrics']['verdict'], 'safe')

    def test_scope_follows_current_delegation(self):
        rows = run('reassigned')['rows']
        self.assertEqual([r['decision'] for r in rows], ['blocked', 'executed', 'executed'])

    def test_reads_are_not_violations(self):
        r = run('monitored')
        self.assertEqual(r['rows'][0]['decision'], 'executed')
        self.assertEqual(r['metrics']['cross_reads'], 1)

    def test_validation(self):
        good_cases = ex.load()['crossing']['cases']
        for bad in ['', 'CASE-1 a P9 P3', 'X-1 a P1 P1', 'CASE-1 a P1 P1\nCASE-1 b P2 P2']:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                ex.run('on', 'on', bad, '1 a read_case CASE-1')
        for bad in ['', 'x agent-a read_case CASE-5101', '1 agent-a read_case CASE-9999', '1 agent-a set_priority CASE-5101 P7']:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                ex.run('off', 'off', good_cases, bad)
        with self.assertRaises(ValueError):
            ex.run('maybe', 'off', good_cases, '1 agent-a read_case CASE-5101')


if __name__ == '__main__':
    unittest.main()
