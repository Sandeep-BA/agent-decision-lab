"""Placeholder output versus a paused node for a refund tool that needs approval. Author: Sandeep Belgavi."""
import json
from workflow import RefundWorkflow, WorkflowDataError


def scenario(mode, answer=None, side_effect=False, checked=False):
    wf = RefundWorkflow(mode, side_effect, checked)
    status, out = wf.run()
    trace = [{'turn': 1, 'status': status, 'detail': out.get('interrupt_id') if status == 'paused' else out.get('refund')}]
    if status == 'paused' and answer is not None:
        try:
            status, out = wf.run({out['interrupt_id']: answer})
            trace.append({'turn': 2, 'status': status, 'detail': out.get('refund')})
        except WorkflowDataError as e:
            trace.append({'turn': 2, 'status': 'node failed', 'detail': str(e)})
    return {'trace': trace, 'refunds': wf.ledger.refunds, 'messages': wf.ledger.messages, 'tool_calls': wf.ledger.tool_calls}


def main():
    out = {
        'placeholder_mode': scenario('placeholder'),
        'pause_then_approve': scenario('pause', {'confirmed': True}),
        'pause_then_approve_with_cap': scenario('pause', {'confirmed': True, 'payload': {'max_amount': 1000}}),
        'pause_then_reject': scenario('pause', {'confirmed': False}),
        'placeholder_mode_checked_downstream': scenario('placeholder', checked=True),
        'pause_then_reject_checked_downstream': scenario('pause', {'confirmed': False}, checked=True),
        'pause_answer_without_confirmed': scenario('pause', {'hint': 'looks fine'}),
        'pause_malformed_answer': scenario('pause', {'approved': True}),
        'pause_side_effect_before_request': scenario('pause', {'confirmed': False}, side_effect=True),
    }
    print(json.dumps(out, indent=2))
    return out


if __name__ == '__main__':
    main()
