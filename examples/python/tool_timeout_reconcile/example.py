"""Resolve an unknown tool outcome by client reference before any retry. Author: Sandeep Belgavi.

A fake payment service commits a refund and then answers after the client's timeout.
Two tool variants: naive (agent retries on error) and reconciling (lookup by reference).
Standard library only; no network. Run: python example.py
"""
import enum
import json


class Outcome(enum.Enum):
    SUCCEEDED = 'succeeded'
    FAILED = 'failed'
    UNKNOWN = 'unknown'


class FakePaymentService:
    """Synthetic service: commits at commit_s, replies at reply_s; the client gives up at timeout_s."""

    def __init__(self, commit_s=3.0, reply_s=7.0, searchable=True):
        self.refunds, self.commit_s, self.reply_s, self.searchable, self.calls = [], commit_s, reply_s, searchable, 0

    def post_refund(self, ref, amount_cents, timeout_s):
        self.calls += 1
        if amount_cents <= 0:
            return Outcome.FAILED, {'error': 'amount must be positive'}
        # The service commits every valid request it receives (at commit_s), whatever the client does.
        rid = f'R-{5570 + len(self.refunds) + 1}'
        self.refunds.append({'id': rid, 'reference': ref, 'amount_cents': amount_cents})
        if self.reply_s > timeout_s:
            return Outcome.UNKNOWN, None
        return Outcome.SUCCEEDED, self.refunds[-1]

    def find_refund_by_reference(self, ref, timeout_s):
        if not self.searchable:
            return None
        return next((r for r in self.refunds if r['reference'] == ref), None)


class Journal:
    """Attempt rows written before the first call and updated after (in memory here)."""

    def __init__(self):
        self.rows = {}


def issue_refund(client, journal, case_id, purpose, amount_cents):
    ref = f'{case_id}:refund:{purpose}'
    row = journal.rows.get(ref)
    if row and row['state'] == 'succeeded':
        return {'status': 'already_refunded', 'refund_id': row['refund_id'], 'reference': ref}
    journal.rows[ref] = {'state': 'attempting', 'amount_cents': amount_cents}
    outcome, body = client.post_refund(ref, amount_cents, timeout_s=5)
    if outcome is Outcome.UNKNOWN:
        found = client.find_refund_by_reference(ref, timeout_s=5)
        if found is None:
            journal.rows[ref]['state'] = 'pending_reconciliation'
            return {'status': 'pending_reconciliation', 'reference': ref}
        outcome, body = Outcome.SUCCEEDED, found
    if outcome is Outcome.SUCCEEDED:
        journal.rows[ref].update(state='succeeded', refund_id=body['id'])
        return {'status': 'refunded', 'refund_id': body['id'], 'reference': ref}
    journal.rows[ref]['state'] = 'failed'
    return {'status': 'rejected', 'reason': body.get('error', 'unknown')}


def naive_tool(client, case_id, amount_cents):
    """What many tool layers do: a timeout becomes an error the agent may retry."""
    outcome, body = client.post_refund(f'{case_id}:attempt', amount_cents, timeout_s=5)
    return {'status': 'error', 'message': 'request failed'} if outcome is not Outcome.SUCCEEDED else {'status': 'refunded', 'refund_id': body['id']}


def scripted_agent(tool, attempts=2):
    """A stand-in for a model that retries once after an error; no model is called."""
    results = []
    for _ in range(attempts):
        r = tool()
        results.append(r)
        if r['status'] not in ('error',):
            break
    return results


def summary():
    s1 = FakePaymentService()
    naive = scripted_agent(lambda: naive_tool(s1, 'CASE-1042', 1299))
    s2, j = FakePaymentService(), Journal()
    first = issue_refund(s2, j, 'CASE-1042', 'damaged-cover', 1299)
    again = issue_refund(s2, j, 'CASE-1042', 'damaged-cover', 1299)
    s3, j3 = FakePaymentService(searchable=False), Journal()
    pending = issue_refund(s3, j3, 'CASE-1042', 'damaged-cover', 1299)
    s4, j4 = FakePaymentService(reply_s=1.0), Journal()
    fast = issue_refund(s4, j4, 'CASE-1042', 'damaged-cover', 1299)
    s5, j5 = FakePaymentService(), Journal()
    bad = issue_refund(s5, j5, 'CASE-1042', 'damaged-cover', 0)
    return {
        'naive': {'agent_saw': naive, 'refunds_recorded': len(s1.refunds), 'service_calls': s1.calls},
        'reconciling': {'first': first, 'second_request': again, 'refunds_recorded': len(s2.refunds), 'service_calls': s2.calls},
        'lookup_unavailable': {'result': pending, 'refunds_recorded': len(s3.refunds), 'journal_state': j3.rows[pending['reference']]['state']},
        'fast_reply': fast, 'known_failure': bad,
    }


if __name__ == '__main__':
    print(json.dumps(summary(), indent=1))
