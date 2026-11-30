"""A tiny workflow engine with a tool node that needs human confirmation.

Author: Sandeep Belgavi. Original teaching model; synthetic data only. It mirrors the two
behaviours described in google/adk-java commit f98506455b (10 November 2026) without using ADK:

  placeholder  the tool node outputs the tool's "needs confirmation" error map and the
               workflow carries on, so the next node receives it as ordinary input
  pause        the node raises an interrupt with an id, the workflow stops, and a later
               resume with a validated answer reruns the node with that answer

The refund for a help-desk CASE at Belgavi's Book Store is the tool that needs approval.
"""
from dataclasses import dataclass, field

PLACEHOLDER = {'error': 'This tool call requires confirmation, please approve or reject.'}
REJECTED = {'error': 'This tool call is rejected.'}
ANSWER_KEYS = {'confirmed', 'hint', 'payload'}
INTERRUPT_PREFIX = 'wf_tool_confirmation:'


class WorkflowDataError(Exception):
    """The answer to a confirmation request is not a confirmation."""


@dataclass
class Ledger:
    refunds: list = field(default_factory=list)
    messages: list = field(default_factory=list)
    tool_calls: int = 0


@dataclass
class Confirmation:
    confirmed: bool
    hint: str = None
    payload: object = None


def parse_answer(answer, node):
    """Strict answer parsing: unknown keys or wrong types fail the node; a missing 'confirmed' rejects."""
    if not isinstance(answer, dict) or not set(answer) <= ANSWER_KEYS:
        raise WorkflowDataError("The answer to the confirmation request of tool node '%s' is not a ToolConfirmation." % node)
    if answer.get('confirmed') is not None and not isinstance(answer['confirmed'], bool):
        raise WorkflowDataError("The answer to the confirmation request of tool node '%s' is not a ToolConfirmation." % node)
    if answer.get('hint') is not None and not isinstance(answer['hint'], str):
        raise WorkflowDataError("The answer to the confirmation request of tool node '%s' is not a ToolConfirmation." % node)
    return Confirmation(confirmed=answer.get('confirmed') is True, hint=answer.get('hint'), payload=answer.get('payload'))


def refund_tool(ledger, args, confirmation, side_effect_before_request=False):
    """Issues a refund once a person approves. Returns a result map, like a function tool."""
    ledger.tool_calls += 1
    if side_effect_before_request:
        ledger.messages.append('customer emailed about refund of %s for %s' % (args['amount'], args['case']))
    if confirmation is None:
        return 'REQUEST_CONFIRMATION'
    if not confirmation.confirmed:
        return dict(REJECTED)
    limit = (confirmation.payload or {}).get('max_amount')
    amount = min(args['amount'], limit) if limit is not None else args['amount']
    ledger.refunds.append((args['case'], amount))
    return {'refunded': amount, 'case': args['case']}


def notify_node(ledger, refund_output):
    """Downstream node written for the happy path: it treats any map as a refund result."""
    amount = refund_output.get('refunded', 'the requested amount')
    ledger.messages.append('Your refund of %s for %s is on its way.' % (amount, refund_output.get('case', 'your case')))
    return {'notified': True}


def notify_node_checked(ledger, refund_output):
    """Downstream node that treats an error map as a failed step, not as a result."""
    if 'error' in refund_output or 'refunded' not in refund_output:
        ledger.messages.append('No refund was issued for this case; a person will follow up.')
        return {'notified': True, 'refund_issued': False}
    return notify_node(ledger, refund_output)


class Interrupt(Exception):
    def __init__(self, interrupt_id, message, payload):
        super().__init__(interrupt_id)
        self.interrupt_id, self.message, self.payload = interrupt_id, message, payload


class RefundWorkflow:
    """fetch_case -> refund (needs confirmation) -> notify. State survives between turns."""

    def __init__(self, mode, side_effect_before_request=False, checked_downstream=False):
        assert mode in ('placeholder', 'pause')
        self.mode, self.side_effect, self.checked = mode, side_effect_before_request, checked_downstream
        self.ledger, self.done, self.outputs, self.pending = Ledger(), [], {}, None

    def _refund(self, answers):
        args = {'case': self.outputs['fetch_case']['case'], 'amount': self.outputs['fetch_case']['amount']}
        node_path = 'wf@1/refund@1'
        iid = INTERRUPT_PREFIX + node_path
        confirmation = parse_answer(answers[iid], 'refund') if iid in answers else None
        result = refund_tool(self.ledger, args, confirmation, self.side_effect)
        if result != 'REQUEST_CONFIRMATION':
            return result
        if self.mode == 'placeholder':
            return dict(PLACEHOLDER)
        raise Interrupt(iid, 'Please approve or reject the tool call refund().', {'tool_name': 'refund', 'args': args})

    def run(self, answers=None):
        """Runs from the first unfinished node. Returns ('paused', interrupt) or ('done', outputs)."""
        answers = answers or {}
        steps = [('fetch_case', lambda: {'case': 'CASE-4102', 'amount': 1250}),
                 ('refund', lambda: self._refund(answers)),
                 ('notify', lambda: (notify_node_checked if self.checked else notify_node)(self.ledger, self.outputs['refund']))]
        for name, fn in steps:
            if name in self.done:
                continue
            try:
                self.outputs[name] = fn()
            except Interrupt as it:
                self.pending = it
                return 'paused', {'interrupt_id': it.interrupt_id, 'message': it.message, 'payload': it.payload}
            self.done.append(name)
        self.pending = None
        return 'done', dict(self.outputs)
