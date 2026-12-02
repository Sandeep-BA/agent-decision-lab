"""Expected outcomes for this example. Author: Sandeep Belgavi."""
import json
import unittest

import example
import review


class ConvertedAutomation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = example.main()

    def test_matches_recorded_output(self):
        with open('expected.json', encoding='utf-8') as f:
            self.assertEqual(json.loads(json.dumps(self.r)), json.load(f))

    def test_every_converted_switch_is_planned_one_step_at_a_time(self):
        plan = self.r['enable_plan']
        self.assertEqual([p['switch_on'] for p in plan], ['connector Agent: MCP server 1', 'connector help-desk-bot',
                                                          'trigger nightly-returns-digest', 'trigger stock-checker (periodic)'])
        self.assertEqual([p['step'] for p in plan], [1, 2, 3, 4])

    def test_utc_fallback_and_allowlist_change_block_their_steps(self):
        blocked = [p['switch_on'] for p in self.r['enable_plan'] if p['wait_for']]
        self.assertEqual(blocked, ['connector help-desk-bot', 'trigger nightly-returns-digest'])

    def test_automation_missing_from_the_report_is_a_finding(self):
        names = [f['name'] for f in self.r['findings'] if f['finding'].startswith('not in the conversion report')]
        self.assertEqual(names, ['gift-card-expiry-reminder'])

    def test_dropped_failed_and_renamed_items_are_findings(self):
        kinds = sorted({f['finding'].split(':')[0] for f in self.r['findings']})
        self.assertEqual(kinds, ['allowlist changed during conversion', 'converted without some settings', 'dropped for good',
                                 'failed', 'history incomplete', 'not in the conversion report', 'renamed',
                                 'time zone fell back to UTC'])

    def test_nothing_is_planned_for_dropped_or_failed_items(self):
        planned = {p['switch_on'] for p in self.r['enable_plan']}
        self.assertNotIn('trigger weekly-supplier-summary', planned)
        self.assertNotIn('connector Agent: MCP server 2', planned)


if __name__ == '__main__':
    unittest.main()
