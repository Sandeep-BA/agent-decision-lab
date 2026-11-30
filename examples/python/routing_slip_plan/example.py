"""Walk one agent-proposed refund plan through a routing slip, then show three failures. Author: Sandeep Belgavi."""
import json
import os
import slip as S

os.environ.setdefault('ROUTING_SLIP_KEY', 'synthetic-demo-key-not-a-secret')
PLAN = [
    {'step': 'verify_order', 'args': {'order_id': 'ORD-5521'}},
    {'step': 'check_return_window', 'args': {'order_id': 'ORD-5521'}},
    {'step': 'reserve_refund', 'args': {'order_id': 'ORD-5521', 'amount': 42}},
    {'step': 'notify_customer', 'args': {'case_id': 'CASE-4127'}},
    {'step': 'issue_refund', 'args': {'order_id': 'ORD-5521', 'amount': 42}},
]


def ok(args):
    return 'ok'


def main():
    out = {}
    out['bad_plan'] = S.validate([PLAN[2], PLAN[0], {'step': 'issue_refund', 'args': {'order_id': 'ORD-5521', 'amount': 900}}])
    slip = S.issue(PLAN)
    for step in [p['step'] for p in PLAN[:3]]:
        slip = S.process(slip, step, ok)
    out['after_three_steps'] = {'cursor': slip['cursor'], 'status': slip['status']}
    try:
        S.process(slip, 'issue_refund', ok)
    except S.SlipError as e:
        out['skip_ahead'] = str(e)
    tampered = json.loads(json.dumps(slip))
    tampered['itinerary'][4]['args']['amount'] = 420
    try:
        S.process(tampered, 'notify_customer', ok)
    except S.SlipError as e:
        out['tampered'] = str(e)

    def mail_down(args):
        raise RuntimeError('mail service unavailable')
    failed = S.process(slip, 'notify_customer', mail_down)
    out['failed'] = {'status': failed['status'], 'compensate': S.compensation_plan(failed)}
    print(json.dumps(out, indent=2))


if __name__ == '__main__':
    main()
