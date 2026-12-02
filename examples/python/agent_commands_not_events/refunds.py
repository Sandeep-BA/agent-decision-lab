"""An agent that publishes domain events versus an agent that sends commands. Author: Sandeep Belgavi.

Original teaching code with synthetic Belgavi's Book Store orders. No broker, model or network is involved: the
"broker" is an in-memory list of topics with a per-topic writer allowlist, and the agent's proposals are a fixed
fixture standing in for model output.

Design A gives the agent a publish_event tool: whatever it publishes on refund.events is a fact to consumers, so the
ledger pays it. Design B gives the agent a request_refund command tool: the refund service (the owner of the Refund
aggregate) checks the command against current state, records the outcome and only then emits RefundIssued or
RefundRejected. The topic allowlist and an event-shape check make design B enforceable rather than a convention.
"""
from decimal import Decimal

EVENTS_TOPIC, COMMANDS_TOPIC = 'refund.events', 'refund.commands'
WRITERS = {EVENTS_TOPIC: {'refund-service'}, COMMANDS_TOPIC: {'help-desk-agent', 'help-desk-ui'}}
RETURN_WINDOW_DAYS = 30
CENT = Decimal('0.01')


class PermissionDenied(Exception):
    pass


class Broker:
    def __init__(self, enforce_acl):
        self.enforce_acl = enforce_acl
        self.topics = {EVENTS_TOPIC: [], COMMANDS_TOPIC: []}

    def publish(self, principal, topic, message):
        if self.enforce_acl and principal not in WRITERS[topic]:
            raise PermissionDenied(f'{principal} may not write to {topic}')
        self.topics[topic].append(dict(message, _writer=principal))


def check_event_shape(event):
    """A consumer-side guard: a refund event must come from the owner and point at the command that caused it."""
    problems = []
    if event.get('_writer') != 'refund-service':
        problems.append('written by ' + str(event.get('_writer')))
    if not event.get('causation_id'):
        problems.append('no causation_id')
    return problems


class RefundService:
    """Owner of the Refund aggregate. Validates commands against current state and emits events after recording."""

    def __init__(self, orders, broker):
        self.orders = {o['order_id']: dict(o) for o in orders}
        self.broker = broker
        self.seen_commands = {}
        self.log = []

    def handle(self, cmd):
        if cmd['command_id'] in self.seen_commands:
            self.log.append(f"{cmd['command_id']}: duplicate command, returning the recorded outcome")
            return dict(self.seen_commands[cmd['command_id']], duplicate=True)
        order = self.orders.get(cmd['order_id'])
        amount = Decimal(cmd['amount'])
        if order is None:
            outcome = {'status': 'rejected', 'reason': 'unknown order'}
        elif order['refunded'] > 0 and order['refunded'] + amount > Decimal(order['paid']):
            outcome = {'status': 'rejected', 'reason': f"already refunded {order['refunded']} of {order['paid']}"}
        elif amount > Decimal(order['paid']):
            outcome = {'status': 'rejected', 'reason': f"amount {amount} exceeds paid {order['paid']}"}
        elif order['days_since_delivery'] > RETURN_WINDOW_DAYS:
            outcome = {'status': 'needs_person', 'reason': f"delivered {order['days_since_delivery']} days ago, window is {RETURN_WINDOW_DAYS}"}
        else:
            order['refunded'] = order['refunded'] + amount
            outcome = {'status': 'issued', 'reason': 'eligible'}
        # Record first (in a real service: the state change and an outbox row in one transaction), then emit.
        self.seen_commands[cmd['command_id']] = outcome
        event_type = {'issued': 'RefundIssued', 'rejected': 'RefundRejected', 'needs_person': 'RefundNeedsReview'}[outcome['status']]
        self.broker.publish('refund-service', EVENTS_TOPIC, {'type': event_type, 'order_id': cmd['order_id'], 'amount': str(amount),
                                                          'case': cmd['case'], 'causation_id': cmd['command_id'], 'reason': outcome['reason']})
        self.log.append(f"{cmd['command_id']}: {cmd['case']} {cmd['order_id']} {amount} -> {event_type} ({outcome['reason']})")
        return dict(outcome, duplicate=False)


def ledger_payouts(broker, guard):
    """The downstream ledger pays every RefundIssued it accepts. With guard=True it drops events that fail the shape check."""
    paid, dropped = [], []
    for e in broker.topics[EVENTS_TOPIC]:
        if e['type'] != 'RefundIssued':
            continue
        problems = check_event_shape(e) if guard else []
        (dropped if problems else paid).append((e, problems))
    return paid, dropped


def design_a(orders, proposals, enforce_acl=False, guard=False):
    broker = Broker(enforce_acl)
    blocked = []
    for p in proposals:
        try:
            broker.publish('help-desk-agent', EVENTS_TOPIC, {'type': 'RefundIssued', 'order_id': p['order_id'], 'amount': p['amount'], 'case': p['case']})
        except PermissionDenied as exc:
            blocked.append(f"{p['proposal_id']}: {exc}")
    paid, dropped = ledger_payouts(broker, guard)
    return summarise(orders, paid, blocked=blocked, dropped=dropped)


def design_b(orders, proposals):
    broker = Broker(enforce_acl=True)
    svc = RefundService(orders, broker)
    replies = []
    for p in proposals:
        cmd = {'command_id': p['command_id'], 'case': p['case'], 'order_id': p['order_id'], 'amount': p['amount']}
        broker.publish('help-desk-agent', COMMANDS_TOPIC, cmd)
        reply = svc.handle(cmd)
        replies.append({'proposal_id': p['proposal_id'], **reply})
    paid, dropped = ledger_payouts(broker, guard=True)
    out = summarise(orders, paid, dropped=dropped)
    out['replies_to_agent'] = replies
    out['service_log'] = svc.log
    return out


def summarise(orders, paid, blocked=(), dropped=()):
    by_order = {o['order_id']: o for o in orders}
    total = Decimal('0')
    wrong = []
    per_order = {}
    for e, _ in paid:
        amt = Decimal(e['amount'])
        total += amt
        per_order[e['order_id']] = per_order.get(e['order_id'], Decimal('0')) + amt
    for oid, amt in sorted(per_order.items()):
        o = by_order.get(oid)
        allowed = Decimal('0') if o is None or o['days_since_delivery'] > RETURN_WINDOW_DAYS else Decimal(o['paid']) - Decimal(o['refunded'])
        if amt > allowed:
            wrong.append({'order_id': oid, 'paid_out': str(amt.quantize(CENT)), 'allowed': str(allowed.quantize(CENT))})
    excess = sum((Decimal(w['paid_out']) - Decimal(w['allowed']) for w in wrong), Decimal('0'))
    return {'refunds_paid': len(paid), 'money_paid': str(total.quantize(CENT)), 'orders_overpaid': len(wrong), 'overpaid_amount': str(excess.quantize(CENT)),
            'overpaid_detail': wrong, 'publishes_blocked_by_acl': list(blocked), 'events_dropped_by_guard': len(dropped)}
