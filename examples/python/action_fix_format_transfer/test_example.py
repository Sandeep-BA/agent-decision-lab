"""Expected outcomes for the action gate and the repair/damage report. Author: Sandeep Belgavi."""
import json
import unittest

import actions
import example


class ActionGateTest(unittest.TestCase):
    def setUp(self):
        self.out = example.build()

    def test_matches_expected_json(self):
        with open('expected.json', encoding='utf-8') as f:
            self.assertEqual(self.out, json.load(f))

    def test_gate_decisions_same_in_both_formats(self):
        for fmt in ('json', 'markdown'):
            self.assertEqual([r['ok'] for r in self.out['gate'][fmt]], [True, False, True, False], fmt)
        self.assertIn('not in the offered list', self.out['gate']['json'][1]['reason'])
        self.assertIn('TYPE needs a value', self.out['gate']['json'][3]['reason'])
        self.assertIn('unparseable', self.out['gate']['markdown'][3]['reason'])

    def test_repair_and_damage_have_different_denominators(self):
        r = self.out['report']
        self.assertEqual((r['json']['repair_rate'], r['json']['damage_rate']), (0.85, 0.05))
        self.assertEqual((r['markdown']['repair_rate'], r['markdown']['damage_rate']), (0.55, 0.05))
        self.assertEqual((r['json']['invalid_share_after'], r['markdown']['invalid_share_after']), (0.08, 0.17))
        self.assertEqual((r['pooled']['invalid_share_before'], r['pooled']['invalid_share_after']), (0.3, 0.125))

    def test_selector_must_match_exactly(self):
        reply = '{"action": "CLICK", "selector": "//nav/a[3] "}'
        self.assertFalse(actions.check(reply, 'json')['ok'])
        reply = '{"action": "click", "selector": "//nav/a[3]"}'
        self.assertTrue(actions.check(reply, 'json')['ok'])


if __name__ == '__main__':
    unittest.main()
