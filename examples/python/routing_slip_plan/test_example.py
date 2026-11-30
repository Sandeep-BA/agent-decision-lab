"""Tests for the routing slip. Author: Sandeep Belgavi."""
import copy
import json
import unittest
from pathlib import Path
import slip as S
from example import PLAN

KEY = 'synthetic-test-key'


def ok(args):
    return 'ok'


class RoutingSlipTest(unittest.TestCase):
    def test_valid_plan_runs_to_done(self):
        s = S.issue(PLAN, KEY)
        for p in PLAN:
            s = S.process(s, p['step'], ok, KEY)
        self.assertEqual((s['status'], s['cursor']), ('done', 5))

    def test_validation_rejects_order_unknown_steps_and_amounts(self):
        probs = S.validate([PLAN[2], {'step': 'delete_account', 'args': {}}, {'step': 'issue_refund', 'args': {'order_id': 'X', 'amount': 900}}])
        text = ' | '.join(probs)
        self.assertIn('must come after verify_order', text)
        self.assertIn('not a registered step', text)
        self.assertIn('outside 1..150', text)
        with self.assertRaises(S.SlipError):
            S.issue([PLAN[4]], KEY)

    def test_a_step_cannot_skip_ahead(self):
        s = S.issue(PLAN, KEY)
        with self.assertRaisesRegex(S.SlipError, 'cursor points at verify_order'):
            S.process(s, 'issue_refund', ok, KEY)

    def test_tampering_with_any_argument_breaks_the_signature(self):
        s = S.issue(PLAN, KEY)
        t = copy.deepcopy(s)
        t['itinerary'][4]['args']['amount'] = 420
        with self.assertRaisesRegex(S.SlipError, 'signature'):
            S.process(t, 'verify_order', ok, KEY)
        with self.assertRaisesRegex(S.SlipError, 'signature'):
            S.verify(s, 'another-key')

    def test_failure_stops_and_compensates_newest_first(self):
        s = S.issue(PLAN, KEY)
        for p in PLAN[:4]:
            s = S.process(s, p['step'], ok, KEY)

        def boom(args):
            raise RuntimeError('payment provider timeout')
        f = S.process(s, 'issue_refund', boom, KEY)
        self.assertEqual(f['status'], 'failed')
        self.assertEqual(S.compensation_plan(f), ['send_correction', 'release_refund'])
        with self.assertRaisesRegex(S.SlipError, 'failed'):
            S.process(f, 'issue_refund', ok, KEY)

    def test_processing_does_not_mutate_the_input_slip(self):
        s = S.issue(PLAN, KEY)
        before = json.dumps(s, sort_keys=True)
        S.process(s, 'verify_order', ok, KEY)
        self.assertEqual(before, json.dumps(s, sort_keys=True))

    def test_missing_key_is_an_error(self):
        import os
        old = os.environ.pop('ROUTING_SLIP_KEY', None)
        try:
            with self.assertRaises(S.SlipError):
                S.issue(PLAN)
        finally:
            if old is not None:
                os.environ['ROUTING_SLIP_KEY'] = old

    def test_expected_output(self):
        import subprocess, sys
        out = subprocess.run([sys.executable, 'example.py'], capture_output=True, text=True, cwd=Path(__file__).parent, check=True).stdout
        self.assertEqual(json.loads(out), json.loads(Path(__file__).with_name('expected.json').read_text(encoding='utf-8')))


if __name__ == '__main__':
    unittest.main()
