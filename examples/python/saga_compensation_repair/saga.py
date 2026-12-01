"""Compensations fail too: three ways to run a saga's undo path. Author: Sandeep Belgavi.

A book-order saga at Belgavi's Book Store reserves stock, buys a shipping label and captures payment. The fourth step
(hand the parcel to the warehouse) fails, so the saga must undo the first three in reverse order: reverse the payment,
void the label, release the stock. The fake services below fail in scripted ways so the three undo policies can be
compared on identical inputs. Everything is in memory and deterministic.
"""
from dataclasses import dataclass, field

FORWARD = ('reserve_stock', 'create_label', 'capture_payment')
UNDO = {'capture_payment': 'reverse_payment', 'create_label': 'void_label', 'reserve_stock': 'release_stock'}


class Transient(Exception):
    """The call failed before any effect (connection refused, 503)."""


class Permanent(Exception):
    """The service refuses the request and will keep refusing it (for example, the label carrier closed the day)."""


class Unknown(Exception):
    """The call timed out; the effect may or may not have happened."""


@dataclass
class Ledger:
    """What actually happened in the world, independent of what the saga believes."""
    effects: list = field(default_factory=list)

    def count(self, name, order):
        return sum(1 for e, o in self.effects if e == name and o == order)


class Services:
    """Scripted fakes. script maps (undo_name, order) to a list of outcomes consumed per attempt:
    'ok', 'transient', 'permanent', 'unknown_applied' (effect happens, caller times out) or 'unknown_lost'."""

    def __init__(self, ledger, script):
        self.ledger, self.script, self.seen_keys, self.calls = ledger, script, {}, 0

    def call(self, name, order, key=None):
        self.calls += 1
        if key is not None and key in self.seen_keys:          # idempotent receiver: replay the recorded result
            return self.seen_keys[key]
        plan = self.script.get((name, order), [])
        outcome = plan.pop(0) if plan else 'ok'
        if outcome == 'transient':
            raise Transient(name)
        if outcome == 'permanent':
            raise Permanent(name)
        if outcome in ('ok', 'unknown_applied'):
            self.ledger.effects.append((name, order))
            if key is not None:
                self.seen_keys[key] = 'done'
        if outcome.startswith('unknown'):
            raise Unknown(name)
        return 'done'

    def status(self, name, order):
        """A read-only query the deterministic policy uses after an unknown outcome."""
        return 'done' if self.ledger.count(name, order) else 'not found'


def run_forward(svc, order):
    for step in FORWARD:
        svc.call(step, order)
    return list(FORWARD)


def undo_fire_and_forget(svc, order, done):
    """Call each compensation once; log failures and mark the saga compensated anyway."""
    notes = []
    for step in reversed(done):
        try:
            svc.call(UNDO[step], order)
        except (Transient, Permanent, Unknown) as e:
            notes.append(f'{UNDO[step]} failed ({type(e).__name__}), ignored')
    return 'compensated', notes


def undo_agent_improvises(svc, order, done):
    """On any failure, an agent picks another way to make the customer whole (store credit for a failed reversal)."""
    notes = []
    for step in reversed(done):
        try:
            svc.call(UNDO[step], order)
        except (Transient, Permanent, Unknown) as e:
            alt = 'issue_store_credit' if step == 'capture_payment' else 'manual_note'
            svc.call(alt, order)
            notes.append(f'{UNDO[step]} failed ({type(e).__name__}); agent chose {alt}')
    return 'compensated', notes


def undo_deterministic(svc, order, done, max_attempts=4):
    """Retry each compensation with one idempotency key; after an unknown outcome, check status before resending.
    A permanent refusal or exhausted retries opens a repair task for that compensation; the remaining independent
    compensations still run, and the saga ends in repair_required instead of claiming it was compensated."""
    notes, repairs = [], []
    for step in reversed(done):
        name, key = UNDO[step], f'{order}:{UNDO[step]}'
        for attempt in range(1, max_attempts + 1):
            try:
                svc.call(name, order, key=key)
                notes.append(f'{name} done on attempt {attempt}')
                break
            except Transient:
                continue
            except Unknown:
                if svc.status(name, order) == 'done':
                    notes.append(f'{name} timed out but the status check shows it done (attempt {attempt})')
                    break
                continue
            except Permanent:
                notes.append(f'{name} refused permanently; repair task opened')
                repairs.append(name)
                break
        else:
            notes.append(f'{name} still failing after {max_attempts} attempts; repair task opened')
            repairs.append(name)
    return ('repair_required' if repairs else 'compensated'), notes


POLICIES = {'fire_and_forget': undo_fire_and_forget, 'agent_improvises': undo_agent_improvises,
            'deterministic': undo_deterministic}

# One scripted failure per order, applied to every policy.
SCENARIOS = {
    'BB-1501': {},                                                       # every compensation succeeds
    'BB-1502': {('reverse_payment', 'BB-1502'): ['transient', 'transient']},
    'BB-1503': {('reverse_payment', 'BB-1503'): ['unknown_applied']},     # reversed, but the caller timed out
    'BB-1504': {('void_label', 'BB-1504'): ['permanent']},
    'BB-1505': {('release_stock', 'BB-1505'): ['unknown_lost', 'ok']},    # timed out with no effect, then works
    'BB-1506': {('reverse_payment', 'BB-1506'): ['transient'] * 6},       # an outage longer than the retry budget
}


def audit(ledger, order):
    """Compare the world with what a fully compensated order must look like."""
    money_back = ledger.count('reverse_payment', order) + ledger.count('issue_store_credit', order)
    return {'money_returned_times': money_back,
            'label_voided': ledger.count('void_label', order) == 1,
            'stock_released': ledger.count('release_stock', order) == 1,
            'consistent': money_back == 1 and ledger.count('void_label', order) == 1 and ledger.count('release_stock', order) == 1}


def run_policy(name):
    rows = []
    for order, script in SCENARIOS.items():
        ledger = Ledger()
        svc = Services(ledger, {k: list(v) for k, v in script.items()})
        done = run_forward(svc, order)
        state, notes = POLICIES[name](svc, order, done)
        a = audit(ledger, order)
        rows.append({'order': order, 'saga_state': state, **a, 'calls': svc.calls, 'notes': notes})
    s = {'claimed_compensated_but_inconsistent': sum(1 for r in rows if r['saga_state'] == 'compensated' and not r['consistent']),
         'money_returned_twice': sum(1 for r in rows if r['money_returned_times'] > 1),
         'parked_for_repair': sum(1 for r in rows if r['saga_state'] == 'repair_required'),
         'consistent': sum(1 for r in rows if r['consistent'])}
    return {'rows': rows, 'summary': s}
