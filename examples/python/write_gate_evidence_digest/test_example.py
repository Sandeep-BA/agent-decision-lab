"""Expected outcomes of the write gate model. Author: Sandeep Belgavi."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

import model

HERE = Path(__file__).resolve().parent
m = lambda name, **kw: model.run(dict(model.PRESETS[name], **kw))['metrics']


class GateTests(unittest.TestCase):
    def test_full_digest_neither_rejects_valid_nor_writes_forbidden(self):
        r = m('full_digest')
        self.assertEqual((r['valid_requests_rejected'], r['forbidden_refunds_written']), (0, 0))

    def test_dropped_status_with_allow_writes_forbidden_refunds(self):
        r = m('status_dropped_allow')
        self.assertEqual(r['forbidden_refunds_written'], 9)
        self.assertEqual(r['commit_check'], 'caught 9 of 9 forbidden refunds')

    def test_dropped_status_with_reject_blocks_every_refund(self):
        r = m('status_dropped_reject')
        self.assertEqual((r['refunds_written'], r['valid_requests_rejected']), (0, 143))

    def test_escalate_sends_valid_work_to_people(self):
        r = m('status_dropped_escalate')
        self.assertEqual((r['escalated_to_a_person'], r['valid_escalations_without_need']), (185, 143))

    def test_random_drops_trade_rejections_for_forbidden_writes(self):
        self.assertEqual(m('random_drops_reject')['valid_requests_rejected'], 67)
        self.assertEqual(m('random_drops_allow')['forbidden_refunds_written'], 2)
        self.assertEqual(m('random_drops_allow_no_commit_check')['forbidden_refunds_undetected'], 2)

    def test_policy_does_not_matter_without_missing_fields(self):
        a, b = m('full_digest'), m('full_digest', missing_policy='allow')
        self.assertEqual(a, b)

    def test_trace_and_rows(self):
        r = model.run_preset('status_dropped_allow')
        self.assertEqual(r['rows'][1]['missing_at_gate'], r['metrics']['proposed_refunds'])
        self.assertEqual(len(r['trace']), model.TRACE_ROWS + 1)

    def test_invalid_inputs(self):
        for bad in ({'requests': 19}, {'drop_rate': 1.5}, {'missing_policy': 'ask'}, {'f_days': 'maybe'}, {'seed': -1}, {'requests': 20.5}):
            with self.assertRaises(ValueError):
                model.run(dict(model.PRESETS['full_digest'], **bad))

    def test_example_prints_expected(self):
        out = subprocess.run([sys.executable, 'example.py'], cwd=HERE, capture_output=True, text=True, check=True).stdout
        self.assertEqual(json.loads(out), json.loads((HERE / 'expected.json').read_text(encoding='utf-8')))


if __name__ == '__main__':
    unittest.main()
