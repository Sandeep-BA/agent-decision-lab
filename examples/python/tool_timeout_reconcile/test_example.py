"""Tests for tool_timeout_reconcile. Author: Sandeep Belgavi."""
import json, unittest
from pathlib import Path
import example as ex


class T(unittest.TestCase):
    def test_naive_retry_refunds_twice(self):
        s = ex.FakePaymentService()
        seen = ex.scripted_agent(lambda: ex.naive_tool(s, 'CASE-1042', 1299))
        self.assertEqual([r['status'] for r in seen], ['error', 'error'])
        self.assertEqual(len(s.refunds), 2)

    def test_reconcile_finds_committed_refund(self):
        s, j = ex.FakePaymentService(), ex.Journal()
        r = ex.issue_refund(s, j, 'CASE-1042', 'damaged-cover', 1299)
        self.assertEqual(r, {'status': 'refunded', 'refund_id': 'R-5571', 'reference': 'CASE-1042:refund:damaged-cover'})
        again = ex.issue_refund(s, j, 'CASE-1042', 'damaged-cover', 1299)
        self.assertEqual(again['status'], 'already_refunded')
        self.assertEqual((len(s.refunds), s.calls), (1, 1))

    def test_not_found_stays_pending(self):
        s, j = ex.FakePaymentService(searchable=False), ex.Journal()
        r = ex.issue_refund(s, j, 'CASE-1042', 'damaged-cover', 1299)
        self.assertEqual(r['status'], 'pending_reconciliation')
        self.assertEqual(j.rows[r['reference']]['state'], 'pending_reconciliation')

    def test_reference_is_stable(self):
        s, j = ex.FakePaymentService(reply_s=1.0), ex.Journal()
        a = ex.issue_refund(s, j, 'CASE-1042', 'damaged-cover', 1299)
        self.assertEqual(a['status'], 'refunded')
        self.assertNotIn('attempt', a['reference'])

    def test_known_failure_is_not_unknown(self):
        s, j = ex.FakePaymentService(), ex.Journal()
        self.assertEqual(ex.issue_refund(s, j, 'CASE-1042', 'damaged-cover', 0)['status'], 'rejected')

    def test_expected_json(self):
        self.assertEqual(ex.summary(), json.loads((Path(__file__).parent / 'expected.json').read_text(encoding='utf-8')))


if __name__ == '__main__':
    unittest.main()
