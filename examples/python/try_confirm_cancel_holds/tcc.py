"""A Try-Confirm-Cancel participant with expiring holds. Author: Sandeep Belgavi.

Each participant (stock, payment) keeps one record per transaction id:
  TRIED (hold placed, expires at t + ttl), CONFIRMED, CANCELLED, or a CANCEL TOMBSTONE when a
  cancel arrives for a transaction it has never seen. `robust=False` turns off the three rules that
  make TCC safe under retries and reordering: idempotent try/confirm/cancel, the tombstone
  (refuse a try that arrives after its cancel) and refusing to confirm an expired hold.
"""


class Participant:
    def __init__(self, name, available, robust=True):
        self.name, self.available, self.robust = name, available, robust
        self.tx = {}          # tx id -> {'state', 'qty', 'expires'}
        self.log = []

    def _note(self, t, msg):
        self.log.append(f't={t} {self.name}: {msg}')

    def expire(self, now):
        for tx, r in self.tx.items():
            if r['state'] == 'TRIED' and now >= r['expires']:
                r['state'] = 'EXPIRED'; self.available += r['qty']
                self._note(now, f'{tx} hold expired, {r["qty"]} released')

    def try_(self, now, tx, qty, ttl):
        self.expire(now)
        r = self.tx.get(tx)
        if r and self.robust:
            if r['state'] == 'TOMBSTONE':
                self._note(now, f'{tx} try refused: cancel already seen'); return False
            self._note(now, f'{tx} duplicate try ignored ({r["state"]})'); return r['state'] == 'TRIED'
        if self.available < qty:
            self._note(now, f'{tx} try refused: only {self.available} available'); return False
        self.available -= qty
        if r and not self.robust:  # a retried try places a second hold under the same id
            r['qty'] += qty; r['expires'] = now + ttl
        else:
            self.tx[tx] = {'state': 'TRIED', 'qty': qty, 'expires': now + ttl}
        self._note(now, f'{tx} hold {qty} until t={now + ttl}')
        return True

    def confirm(self, now, tx):
        self.expire(now)
        r = self.tx.get(tx)
        if r is None:
            self._note(now, f'{tx} confirm for unknown tx'); return False
        if r['state'] == 'CONFIRMED':
            self._note(now, f'{tx} duplicate confirm ignored'); return True
        if r['state'] == 'EXPIRED':
            if self.robust:
                self._note(now, f'{tx} confirm refused: hold expired'); return False
            self.available -= r['qty']  # naive: confirms anyway, stock goes negative if resold
        r['state'] = 'CONFIRMED'; self._note(now, f'{tx} confirmed {r["qty"]}')
        return True

    def cancel(self, now, tx):
        self.expire(now)
        r = self.tx.get(tx)
        if r is None:
            if self.robust:
                self.tx[tx] = {'state': 'TOMBSTONE', 'qty': 0, 'expires': None}
                self._note(now, f'{tx} cancel before try: tombstone written')
            else:
                self._note(now, f'{tx} cancel for unknown tx ignored')
            return True
        if r['state'] == 'TRIED':
            self.available += r['qty']; r['state'] = 'CANCELLED'; self._note(now, f'{tx} cancelled, {r["qty"]} released')
        elif r['state'] == 'CONFIRMED':
            self._note(now, f'{tx} cancel after confirm refused'); return False
        return True

    def held(self):
        return sum(r['qty'] for r in self.tx.values() if r['state'] == 'TRIED')


def run(script, robust, stock=3, funds=100):
    """script: list of (t, participant, op, tx, qty). Returns final state and anomalies."""
    p = {'stock': Participant('stock', stock, robust), 'payment': Participant('payment', funds, robust)}
    results = []
    end = 0
    for t, who, op, tx, qty in script:
        end = max(end, t)
        part = p[who]
        ok = {'try': lambda: part.try_(t, tx, qty, ttl=60), 'confirm': lambda: part.confirm(t, tx),
              'cancel': lambda: part.cancel(t, tx)}[op]()
        results.append((t, who, op, tx, ok))
    for part in p.values():
        part.expire(end)
    open_after_finish = {k: v.held() for k, v in p.items()}  # holds nobody will confirm or cancel
    return {
        'stock_available': p['stock'].available, 'funds_available': p['payment'].available,
        'oversold': max(0, -p['stock'].available), 'holds_open_after_coordinator_finished': open_after_finish,
        'confirmed': {k: sorted(tx for tx, r in v.tx.items() if r['state'] == 'CONFIRMED') for k, v in p.items()},
        'log': p['stock'].log + p['payment'].log,
    }
