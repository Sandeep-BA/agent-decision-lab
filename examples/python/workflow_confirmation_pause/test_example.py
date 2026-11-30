"""Tests for the confirmation pause example. Author: Sandeep Belgavi."""
import json, subprocess, sys, unittest
from pathlib import Path
from workflow import RefundWorkflow, WorkflowDataError, parse_answer, PLACEHOLDER

HERE = Path(__file__).resolve().parent
IID = 'wf_tool_confirmation:wf@1/refund@1'


class ConfirmationTests(unittest.TestCase):
    def test_example_output_matches_expected(self):
        out = subprocess.run([sys.executable, 'example.py'], cwd=HERE, capture_output=True, text=True, check=True).stdout
        self.assertEqual(json.loads(out), json.loads((HERE / 'expected.json').read_text(encoding='utf-8')))

    def test_placeholder_flows_downstream_as_data(self):
        wf = RefundWorkflow('placeholder')
        status, out = wf.run()
        self.assertEqual((status, out['refund']), ('done', PLACEHOLDER))
        self.assertEqual(wf.ledger.refunds, [])
        self.assertIn('on its way', wf.ledger.messages[0])

    def test_pause_stops_before_the_next_node(self):
        wf = RefundWorkflow('pause')
        status, out = wf.run()
        self.assertEqual((status, out['interrupt_id']), ('paused', IID))
        self.assertEqual(wf.ledger.messages, [])
        self.assertEqual(out['payload']['args'], {'case': 'CASE-4102', 'amount': 1250})

    def test_approval_reruns_the_node_once_more_and_refunds_once(self):
        wf = RefundWorkflow('pause')
        wf.run()
        status, _ = wf.run({IID: {'confirmed': True}})
        self.assertEqual(status, 'done')
        self.assertEqual(wf.ledger.refunds, [('CASE-4102', 1250)])
        self.assertEqual(wf.ledger.tool_calls, 2)

    def test_missing_confirmed_rejects(self):
        self.assertFalse(parse_answer({'hint': 'ok'}, 'refund').confirmed)

    def test_malformed_answers_fail_the_node(self):
        for bad in ('approved', {'approved': True}, {'confirmed': 'yes'}, {'confirmed': True, 'hint': ['yes']}):
            with self.assertRaises(WorkflowDataError, msg=repr(bad)):
                parse_answer(bad, 'refund')

    def test_side_effect_before_the_request_repeats_on_rerun(self):
        wf = RefundWorkflow('pause', side_effect_before_request=True)
        wf.run()
        wf.run({IID: {'confirmed': False}})
        self.assertEqual(sum('emailed' in m for m in wf.ledger.messages), 2)

    def test_checked_downstream_reports_no_refund(self):
        wf = RefundWorkflow('pause', checked_downstream=True)
        wf.run()
        wf.run({IID: {'confirmed': False}})
        self.assertEqual(wf.ledger.messages, ['No refund was issued for this case; a person will follow up.'])


if __name__ == '__main__':
    unittest.main()
