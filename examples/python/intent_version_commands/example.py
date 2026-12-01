"""Run the synthetic refund script through three receivers and print a comparison. Author: Sandeep Belgavi."""
import json

from intents import IntentKeyReceiver, RequestKeyReceiver, VersionedReceiver, run, score

# CASE-4101: Geetha's refund agent at Belgavi's Book Store. Amounts are synthetic.
SCRIPT = [
    {'op': 'submit', 'label': 'A1 first plan', 'intent_id': 'refund:BB-1201', 'version': 1, 'request_key': 'r-01', 'payload': {'order': 'BB-1201', 'amount': 30.00, 'reason': 'damaged'}},
    {'op': 'submit', 'label': 'A1 retry after timeout (same planner)', 'intent_id': 'refund:BB-1201', 'version': 1, 'request_key': 'r-01', 'payload': {'reason': 'damaged', 'amount': 30.00, 'order': 'BB-1201'}},
    {'op': 'submit', 'label': 'A1 retry after planner restart (new request key)', 'intent_id': 'refund:BB-1201', 'version': 1, 'request_key': 'r-02', 'payload': {'order': 'BB-1201', 'amount': 30.00, 'reason': 'damaged'}},
    {'op': 'submit', 'label': 'A2 revised: shipping is not refundable', 'intent_id': 'refund:BB-1201', 'version': 2, 'request_key': 'r-03', 'payload': {'order': 'BB-1201', 'amount': 24.00, 'reason': 'damaged'}},
    {'op': 'submit', 'label': 'A bug: v2 resent with a different amount', 'intent_id': 'refund:BB-1201', 'version': 2, 'request_key': 'r-04', 'payload': {'order': 'BB-1201', 'amount': 26.00, 'reason': 'damaged'}},
    {'op': 'submit', 'label': 'B1 plan for a second order', 'intent_id': 'refund:BB-1207', 'version': 1, 'request_key': 'r-05', 'payload': {'order': 'BB-1207', 'amount': 12.50, 'reason': 'late'}},
    {'op': 'settle', 'label': 'payment job runs', 'intent_id': None},
    {'op': 'submit', 'label': 'B2 revision after B1 was paid', 'intent_id': 'refund:BB-1207', 'version': 2, 'request_key': 'r-06', 'payload': {'order': 'BB-1207', 'amount': 10.00, 'reason': 'late'}},
    {'op': 'submit', 'label': 'A1 stale retry arrives late', 'intent_id': 'refund:BB-1201', 'version': 1, 'request_key': 'r-01', 'payload': {'order': 'BB-1201', 'amount': 30.00, 'reason': 'damaged'}},
    {'op': 'settle', 'label': 'payment job runs again', 'intent_id': None},
]
# What the final plans intended. B2 lowered BB-1207 after it was paid: correct handling is to pay 12.50 once and
# raise a correction; that is why 12.50 is the wanted amount for the refund itself.
WANTED = {'refund:BB-1201': 24.00, 'refund:BB-1207': 12.50}


def main() -> dict:
    out = {}
    for cls in (RequestKeyReceiver, IntentKeyReceiver, VersionedReceiver):
        r = run(cls(), SCRIPT)
        out[cls.name] = {'score': score(r, WANTED), 'trace': r['trace'], 'effects': r['effects']}
    return out


if __name__ == '__main__':
    result = main()
    for name, r in result.items():
        print(name, json.dumps(r['score']))
    with open('expected.json', 'w', encoding='utf-8', newline='\n') as f:
        json.dump(result, f, indent=1)
        f.write('\n')
