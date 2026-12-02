"""Which PostgreSQL timeout fires first for a workload, and what it ends. Author: Sandeep Belgavi.

A workload is a list of ('stmt', ms) and ('idle', ms) segments inside one transaction. Each
timeout is in ms, 0 meaning off, as in postgresql.conf. The rules follow the PostgreSQL 18 docs
and were checked against recorded_pg18.4.json:
  statement_timeout                  cancels the statement (57014); the session survives;
                                     inside BEGIN the transaction is aborted (25P02 until ROLLBACK)
  idle_in_transaction_session_timeout ends the session while it idles inside a transaction
  transaction_timeout (PG 17+)       ends the session; also covers a single autocommit statement
  idle_session_timeout               ends the session while it idles outside a transaction
"""

ENDS = {'statement_timeout': 'statement', 'idle_in_transaction_session_timeout': 'session',
        'transaction_timeout': 'session', 'idle_session_timeout': 'session'}
CLIENT_SEES = {
    'statement_timeout': 'QueryCanceled 57014',
    'idle_in_transaction_session_timeout': 'OperationalError: server closed the connection (on the next call)',
    'transaction_timeout': 'TransactionTimeout 25P04, connection closed',
    'idle_session_timeout': 'OperationalError: server closed the connection (on the next call)',
}


def first_to_fire(segments, statement_timeout=0, idle_in_transaction_session_timeout=0,
                  transaction_timeout=0, explicit_transaction=True):
    """Return (timeout name or None, ms into the transaction when it fires, segment index)."""
    t = 0
    for i, (kind, ms) in enumerate(segments):
        candidates = []
        if transaction_timeout:
            candidates.append((transaction_timeout - t, 'transaction_timeout'))
        if kind == 'stmt' and statement_timeout:
            candidates.append((statement_timeout, 'statement_timeout'))
        if kind == 'idle' and explicit_transaction and idle_in_transaction_session_timeout:
            candidates.append((idle_in_transaction_session_timeout, 'idle_in_transaction_session_timeout'))
        fire = [(d, name) for d, name in candidates if 0 <= d < ms]
        if fire:
            d, name = min(fire)
            return name, t + d, i
        t += ms
    return None, t, None


def explain(segments, **settings):
    name, at, seg = first_to_fire(segments, **settings)
    if name is None:
        return {'fires': None, 'finished_ms': at}
    explicit = settings.get('explicit_transaction', True)
    out = {'fires': name, 'at_ms': at, 'segment': seg, 'ends': ENDS[name], 'client_sees': CLIENT_SEES[name]}
    if name == 'statement_timeout' and explicit:
        out['then'] = 'transaction aborted: every statement fails with 25P02 until ROLLBACK'
    elif ENDS[name] == 'session':
        out['then'] = 'uncommitted work rolled back, row locks released, the pool must discard the connection'
    return out
