"""Order of checks around an approved tool call, and a request budget across checkpoint restores. Author: Sandeep Belgavi.

A synthetic agent runtime, not the OpenAI Agents SDK. It models two behaviours the SDK's v0.24.0-alpha.8 prerelease
notes (16 November 2026) describe, so their effect can be counted:
  - strict tool arguments are validated before the approval prompt and before the callback; an invalid call returns
    a retryable error to the model (order 'validate_first'), against an order that asks the reviewer first;
  - a request budget keeps the allowance already spent when a supported checkpoint is restored ('carry'), against
    a runtime that starts a fresh budget in every process ('reset').
No model, provider or SDK is called. The model is a fixed script of tool calls. All data is synthetic.
"""
from __future__ import annotations

import json

REFUND_SCHEMA = {'order_id': str, 'amount': float}

# CASE-6101: Jenya asks the help-desk agent at Belgavi's Book Store for a refund. Each entry is one model sample.
SCRIPT = [
    {'tool': 'refund', 'args': {'order_id': 'BB-2210', 'amount': 'twenty'}},       # invalid: amount is not a number
    {'tool': 'refund', 'args': {'order': 'BB-2210', 'amount': 20.0}},              # invalid: wrong field name
    {'tool': 'refund', 'args': {'order_id': 'BB-2210', 'amount': 20.0}},           # valid, needs approval
    {'tool': 'lookup', 'args': {'order_id': 'BB-2210'}},
    {'tool': 'lookup', 'args': {'order_id': 'BB-2211'}},
    {'tool': 'lookup', 'args': {'order_id': 'BB-2212'}},
    {'final': 'Refund of 20.00 approved for BB-2210.'},
]
NEEDS_APPROVAL = {'refund'}


def valid(tool, args):
    if tool != 'refund':
        return True
    if set(args) != set(REFUND_SCHEMA):
        return False
    return all(isinstance(args[k], t) for k, t in REFUND_SCHEMA.items())


class BudgetExceeded(Exception):
    pass


def run(order: str, budget_mode: str, max_requests: int, restarts: int) -> dict:
    """restarts: how many times the process restarts while the refund waits for approval (checkpoint, then restore)."""
    assert order in ('approve_first', 'validate_first') and budget_mode in ('carry', 'reset')
    log, prompts, prompts_invalid, callbacks, admissions = [], 0, 0, [], 0
    used = 0                    # the budget counter the current process enforces
    i = 0
    status = 'completed'
    try:
        while i < len(SCRIPT):
            if used >= max_requests:
                raise BudgetExceeded()
            used += 1
            admissions += 1
            step = SCRIPT[i]
            i += 1
            if 'final' in step:
                log.append(f'sample {admissions}: final answer')
                break
            tool, args = step['tool'], step['args']
            ok = valid(tool, args)
            if order == 'validate_first' and not ok:
                log.append(f'sample {admissions}: {tool} args invalid, retryable error to the model, no prompt')
                continue
            if tool in NEEDS_APPROVAL:
                prompts += 1
                if not ok:
                    prompts_invalid += 1
                for r in range(restarts if ok else 0):
                    saved = used
                    log.append(f'sample {admissions}: waiting for approval; checkpoint saved with {saved} used; process restart {r + 1}')
                    used = saved if budget_mode == 'carry' else 0
                log.append(f'sample {admissions}: reviewer approves {tool} {json.dumps(args)}')
            if not ok:
                log.append(f'sample {admissions}: {tool} args invalid after approval, retryable error to the model')
                continue
            callbacks.append(tool)
            log.append(f'sample {admissions}: {tool} runs')
    except BudgetExceeded:
        status = 'stopped: request budget exhausted'
        log.append(f'admission {admissions + 1} refused: {used} of {max_requests} requests used')
    return {'order': order, 'budget_mode': budget_mode, 'max_requests': max_requests, 'restarts': restarts,
            'status': status, 'sampling_requests': admissions, 'over_budget_by': max(0, admissions - max_requests),
            'reviewer_prompts': prompts, 'prompts_for_invalid_args': prompts_invalid,
            'callbacks_run': callbacks, 'log': log}
