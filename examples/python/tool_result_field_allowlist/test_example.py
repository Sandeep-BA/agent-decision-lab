"""Tests for the tool result allowlist. Author: Sandeep Belgavi. Standard library only."""
import json
import unittest
from pathlib import Path

import projection as p

HERE = Path(__file__).resolve().parent


class Projection(unittest.TestCase):
    def test_only_allowlisted_fields_reach_the_model(self):
        view, report = p.project(p.records()[0])
        self.assertEqual(set(view['result']), set(p.ALLOWLIST['fields']))
        self.assertEqual(view['projection_version'], 3)
        self.assertIn('risk_score', report['dropped'])

    def test_missing_allowlisted_field_is_reported_not_invented(self):
        rec = dict(p.records()[0])
        del rec['amount']
        view, report = p.project(rec)
        self.assertNotIn('amount', view['result'])
        self.assertEqual(report['missing'], ['amount'])

    def test_additions_are_detected_and_reviewed_ones_are_quiet(self):
        self.assertEqual(p.upstream_additions(p.records()), ['internal', 'internal.warehouse_note', 'loyalty_tier', 'risk_score'])
        self.assertEqual(p.upstream_additions(p.records(), known_dropped=['internal', 'internal.warehouse_note', 'loyalty_tier', 'risk_score']), [])

    def test_replay_shows_behaviour_change_before_exposure(self):
        risk = p.replay(p.records(), p.ALLOWLIST, p.with_field(p.ALLOWLIST, 'risk_score', 'number'))
        self.assertEqual(risk['changed'], 3)
        tier = p.replay(p.records(), p.ALLOWLIST, p.with_field(p.ALLOWLIST, 'loyalty_tier', 'string'))
        self.assertEqual(tier['changes'], [{'order_id': 'BB-9005', 'before': 'escalate', 'after': 'approve'}])

    def test_unchanged_projection_replays_identically(self):
        self.assertEqual(p.replay(p.records(), p.ALLOWLIST, p.ALLOWLIST)['changed'], 0)

    def test_example_output_is_pinned(self):
        self.assertEqual(p.build(), json.loads((HERE / 'expected.json').read_text(encoding='utf-8')))


if __name__ == '__main__':
    unittest.main()
