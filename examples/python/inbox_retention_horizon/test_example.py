"""Author: Sandeep Belgavi. Expected outcomes of the inbox retention model (also asserted by the site lab)."""
import json
import unittest
from pathlib import Path

from example import parse, required_retention, simulate

FIX = json.loads((Path(__file__).with_name('fixtures.json')).read_text(encoding='utf-8'))


def run(name, **over):
    f = dict(FIX[name], **over)
    return simulate(parse(f['deliveries']), f['retentionHours'], f['keyMode'], f['extendOnDuplicate'])


class InboxRetentionTest(unittest.TestCase):
    def test_week_retention_misses_dlq_redrive(self):
        m = run('week')['metrics']
        self.assertEqual((m['applied'], m['duplicatesApplied'], m['duplicatesCaught']), (4, 2, 1))
        self.assertEqual(m['longestRedeliveryGapHours'], 200)

    def test_retention_past_dlq_horizon_catches_everything(self):
        m = run('horizon')['metrics']
        self.assertEqual((m['verdict'], m['applied'], m['duplicatesCaught']), ('safe', 2, 3))

    def test_replanned_command_needs_intent_key(self):
        self.assertEqual(run('replan')['metrics']['duplicatesApplied'], 1)
        self.assertEqual(run('replan_intent')['metrics']['duplicatesApplied'], 0)

    def test_offset_reset_replays_past_short_retention(self):
        r = run('offset_reset')
        self.assertEqual(r['metrics']['duplicatesApplied'], 1)
        again = [row['command'] for row in r['rows'] if row['effect'].startswith('APPLIED AGAIN')]
        self.assertEqual(again, ['CMD-301'])

    def test_refreshing_on_duplicate_survives_a_retry_storm(self):
        self.assertEqual(run('retry_storm_extend')['metrics']['duplicatesApplied'], 0)
        self.assertEqual(run('retry_storm_no_extend')['metrics']['duplicatesApplied'], 1)

    def test_required_retention_is_longest_path_plus_skew(self):
        self.assertEqual(required_retention({'a': 0.5, 'b': 360, 'c': 168}), 361)

    def test_boundary_is_inclusive(self):
        r = simulate(parse('0 C-1 i:1 first\n10 C-1 i:1 dlq-redrive'), 10)
        self.assertEqual(r['metrics']['duplicatesApplied'], 0)
        r = simulate(parse('0 C-1 i:1 first\n10.5 C-1 i:1 dlq-redrive'), 10)
        self.assertEqual(r['metrics']['duplicatesApplied'], 1)

    def test_invalid_input_is_rejected(self):
        for bad in ('', 'x C-1 i first', '1 C-1 i:1 carrier-pigeon', '1 C-1 first'):
            with self.assertRaises(ValueError):
                parse(bad)
        with self.assertRaises(ValueError):
            simulate(parse('0 C-1 i:1 first'), 0)

    def test_expected_json_matches(self):
        expected = json.loads((Path(__file__).with_name('expected.json')).read_text(encoding='utf-8'))
        for name in FIX:
            self.assertEqual(run(name)['metrics'], expected[name], name)


if __name__ == '__main__':
    unittest.main()
