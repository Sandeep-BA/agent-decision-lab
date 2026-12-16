"""Tests: each boundary rule on the synthetic message log. Author: Sandeep Belgavi."""
import json
import unittest
from pathlib import Path

from context_map import ARROWS, CONTEXTS, check, replay

MSGS = {m['id']: m for m in json.loads((Path(__file__).parent / 'synthetic_messages.json').read_text(encoding='utf-8'))}


class ContextMapTest(unittest.TestCase):
    def test_valid_messages_cross(self):
        for i in ('m01', 'm04', 'm06', 'm09'):
            self.assertEqual(check(MSGS[i]), [], i)

    def test_foreign_term_is_named(self):
        self.assertEqual(check(MSGS['m02']), ['unknown field parcel_value (a parcel term from another context)'])

    def test_prose_between_agents_is_rejected(self):
        self.assertEqual(check(MSGS['m03']), ['body is not a structured message'])

    def test_unpublished_condition_code(self):
        self.assertIn('condition_code is not in the published list', check(MSGS['m05']))

    def test_orchestrator_cannot_authorize_returns(self):
        self.assertEqual(check(MSGS['m07']), ['no arrow customer_care -> billing for ReturnAuthorized'])

    def test_amount_as_string_is_rejected(self):
        self.assertEqual(check(MSGS['m08']), ['authorized_amount has the wrong type'])

    def test_replay_counts(self):
        rows = replay(MSGS.values())
        self.assertEqual(sum(not r['accepted'] for r in rows), 6)
        self.assertEqual(len(rows), 10)

    def test_every_arrow_connects_known_contexts(self):
        for src, dst, _, _ in ARROWS:
            self.assertIn(src, CONTEXTS); self.assertIn(dst, CONTEXTS)


if __name__ == '__main__':
    unittest.main()
