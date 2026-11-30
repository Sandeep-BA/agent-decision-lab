"""A routing slip for an agent-proposed plan: validate once, sign, then let each step only advance it. Author: Sandeep Belgavi.

The agent proposes the itinerary. Deterministic code owns everything after that: the registry of steps,
the policy checks, the signature over the itinerary, the cursor and the compensation order.
Standard library only. The signing key is read from ROUTING_SLIP_KEY; tests pass a synthetic key.
"""
import copy
import hashlib
import hmac
import json
import os

# Step registry: what each step needs before it, its argument checks and how to undo it.
REGISTRY = {
    'verify_order': {'requires': [], 'args': {'order_id'}, 'compensate': None},
    'check_return_window': {'requires': ['verify_order'], 'args': {'order_id'}, 'compensate': None},
    'reserve_refund': {'requires': ['verify_order', 'check_return_window'], 'args': {'order_id', 'amount'}, 'compensate': 'release_refund'},
    'notify_customer': {'requires': ['reserve_refund'], 'args': {'case_id'}, 'compensate': 'send_correction'},
    'issue_refund': {'requires': ['reserve_refund'], 'args': {'order_id', 'amount'}, 'compensate': 'reverse_refund'},
}
MAX_REFUND = 150
MAX_STEPS = 6


class SlipError(Exception):
    pass


def _canonical(itinerary):
    return json.dumps(itinerary, sort_keys=True, separators=(',', ':')).encode('utf-8')


def _key(key):
    k = key if key is not None else os.environ.get('ROUTING_SLIP_KEY')
    if not k:
        raise SlipError('no signing key: set ROUTING_SLIP_KEY')
    return k.encode('utf-8')


def validate(itinerary):
    """Return a list of problems; an empty list means the plan may be signed."""
    problems = []
    if not 1 <= len(itinerary) <= MAX_STEPS:
        problems.append(f'plan has {len(itinerary)} steps; allowed 1 to {MAX_STEPS}')
    seen = []
    for i, step in enumerate(itinerary):
        name = step.get('step')
        spec = REGISTRY.get(name)
        if spec is None:
            problems.append(f'step {i}: {name!r} is not a registered step')
            continue
        if set(step.get('args', {})) != spec['args']:
            problems.append(f'step {i}: {name} needs arguments {sorted(spec["args"])}')
        for need in spec['requires']:
            if need not in seen:
                problems.append(f'step {i}: {name} must come after {need}')
        if name in seen:
            problems.append(f'step {i}: {name} appears twice')
        amount = step.get('args', {}).get('amount')
        if amount is not None and not (isinstance(amount, int) and 0 < amount <= MAX_REFUND):
            problems.append(f'step {i}: amount {amount!r} is outside 1..{MAX_REFUND}; route to a person instead')
        seen.append(name)
    return problems


def issue(itinerary, key=None):
    problems = validate(itinerary)
    if problems:
        raise SlipError('; '.join(problems))
    it = copy.deepcopy(itinerary)
    sig = hmac.new(_key(key), _canonical(it), hashlib.sha256).hexdigest()
    return {'itinerary': it, 'signature': sig, 'cursor': 0, 'results': [], 'status': 'running'}


def verify(slip, key=None):
    expected = hmac.new(_key(key), _canonical(slip['itinerary']), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, slip['signature']):
        raise SlipError('itinerary does not match its signature')


def process(slip, me, handler, key=None):
    """Run one step. `me` is the processor's own step name; it may only run the step at the cursor."""
    verify(slip, key)
    if slip['status'] != 'running':
        raise SlipError(f'slip is {slip["status"]}')
    if slip['cursor'] >= len(slip['itinerary']):
        raise SlipError('slip is already complete')
    step = slip['itinerary'][slip['cursor']]
    if step['step'] != me:
        raise SlipError(f'{me} received the slip but the cursor points at {step["step"]}')
    out = copy.deepcopy(slip)
    try:
        result = handler(step['args'])
    except Exception as e:  # the step failed: stop and let the caller compensate
        out['status'] = 'failed'
        out['results'].append({'step': me, 'ok': False, 'error': str(e)})
        return out
    out['results'].append({'step': me, 'ok': True, 'result': result})
    out['cursor'] += 1
    if out['cursor'] == len(out['itinerary']):
        out['status'] = 'done'
    return out


def compensation_plan(slip):
    """Undo actions for completed steps, newest first. Steps without side effects need none."""
    plan = []
    for r in reversed(slip['results']):
        if r['ok']:
            undo = REGISTRY[r['step']]['compensate']
            if undo:
                plan.append(undo)
    return plan
