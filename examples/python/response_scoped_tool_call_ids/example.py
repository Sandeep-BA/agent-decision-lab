"""A help-desk agent at Belgavi's Book Store reuses call_0 across two responses. Author: Sandeep Belgavi."""
import json

from ids import STRICT_ID, pair_by_id, qualify, qualify_colon, run_tools_cached_by_id, run_tools_scoped

REFUNDS = []


def lookup_order(order):
    return {'order': order, 'status': 'delivered', 'paid': '18.50'}


def issue_refund(order, amount):
    REFUNDS.append((order, amount))
    return {'order': order, 'refunded': amount}


TOOLS = {'lookup_order': lookup_order, 'issue_refund': issue_refund}

# Two model responses in one conversation for CASE-2207. The provider numbers calls per response.
HISTORY = [
    {'response_id': 'resp_7f3a', 'calls': [{'id': 'call_0', 'name': 'lookup_order', 'args': {'order': 'ORD-5531'}}]},
    {'response_id': 'resp_9c41', 'calls': [{'id': 'call_0', 'name': 'issue_refund', 'args': {'order': 'ORD-5531', 'amount': '18.50'}},
                                           {'id': 'call_1', 'name': 'lookup_order', 'args': {'order': 'ORD-5531'}}]},
]


def main():
    REFUNDS.clear()
    executed, results = run_tools_cached_by_id(HISTORY, TOOLS)
    naive = {'tools_executed': executed, 'refunds_issued': len(REFUNDS),
             'result_returned_for_issue_refund': results[1]['result'],
             'pairing_by_id': pair_by_id(HISTORY, results)}
    REFUNDS.clear()
    executed, results = run_tools_scoped(HISTORY, TOOLS)
    scoped = {'tools_executed': executed, 'refunds_issued': len(REFUNDS),
              'result_returned_for_issue_refund': results[1]['result'],
              'qualified_ids': [r['id'] for r in results]}
    switch = {}
    for label, fn in (('colon_form', qualify_colon), ('suffix_form', qualify)):
        ids = [fn(r['response_id'], c['id']) for r in HISTORY for c in r['calls']]
        switch[label] = {'ids': ids, 'unique': len(set(ids)) == len(ids),
                         'accepted_by_strict_pattern': all(STRICT_ID.match(i) for i in ids)}
    switch['raw_ids'] = {'ids': [c['id'] for r in HISTORY for c in r['calls']]}
    switch['raw_ids']['unique'] = len(set(switch['raw_ids']['ids'])) == 3
    return {'naive_cache_by_call_id': naive, 'scoped_by_response': scoped, 'ids_for_another_provider': switch}


if __name__ == '__main__':
    print(json.dumps(main(), indent=2))
