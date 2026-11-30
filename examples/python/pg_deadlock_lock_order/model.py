"""Rule model of row-lock waits and deadlock detection, after PostgreSQL's documented behaviour. Author: Sandeep Belgavi.

Each transaction locks its rows one at a time in the order given (or sorted), pausing `step_ms`
between locks, then commits `hold_ms` after its last lock. A transaction that finds a row locked
waits in a FIFO queue for that row. When it has waited `deadlock_timeout_ms`, it runs one deadlock
check: if following "waits for the holder of" from it leads back to itself, it aborts itself with
SQLSTATE 40P01 and releases its locks. If there is no cycle yet, it keeps waiting and does not check
again; a transaction that closes a cycle later finds it when its own timer fires. This matches the
probe in pg_probe.py on PostgreSQL 18.4. PostgreSQL documents that which transaction is aborted is
hard to predict and should not be relied upon; the model picks the one whose timer fires first.
Whole milliseconds, row locks only, no lock modes, no soft-deadlock queue rearrangement.
"""
import copy

LIMITS = ('Rule model in whole milliseconds; row locks only, one lock mode, FIFO queues, one check per wait, '
          'no soft-deadlock rearrangement. The two-session cases were measured on PostgreSQL 18.4; the '
          'others are model results. PostgreSQL does not promise which transaction it aborts.')

PRESETS = {
    'opposite_order': {'deadlock_timeout_ms': 1000, 'step_ms': 300, 'hold_ms': 0, 'sort_keys': False, 'retry': False, 'retry_delay_ms': 50,
                       'txns': [{'name': 'T1', 'start_ms': 0, 'keys': [1, 2]}, {'name': 'T2', 'start_ms': 150, 'keys': [2, 1]}]},
    'opposite_order_200ms': {'deadlock_timeout_ms': 200, 'step_ms': 300, 'hold_ms': 0, 'sort_keys': False, 'retry': False, 'retry_delay_ms': 50,
                             'txns': [{'name': 'T1', 'start_ms': 0, 'keys': [1, 2]}, {'name': 'T2', 'start_ms': 150, 'keys': [2, 1]}]},
    'sorted_keys': {'deadlock_timeout_ms': 1000, 'step_ms': 300, 'hold_ms': 0, 'sort_keys': True, 'retry': False, 'retry_delay_ms': 50,
                    'txns': [{'name': 'T1', 'start_ms': 0, 'keys': [1, 2]}, {'name': 'T2', 'start_ms': 150, 'keys': [2, 1]}]},
    'retry_after_abort': {'deadlock_timeout_ms': 1000, 'step_ms': 300, 'hold_ms': 0, 'sort_keys': False, 'retry': True, 'retry_delay_ms': 50,
                          'txns': [{'name': 'T1', 'start_ms': 0, 'keys': [1, 2]}, {'name': 'T2', 'start_ms': 150, 'keys': [2, 1]}]},
    'three_way_cycle': {'deadlock_timeout_ms': 1000, 'step_ms': 200, 'hold_ms': 50, 'sort_keys': False, 'retry': False, 'retry_delay_ms': 50,
                        'txns': [{'name': 'T1', 'start_ms': 0, 'keys': [1, 2]}, {'name': 'T2', 'start_ms': 20, 'keys': [2, 3]}, {'name': 'T3', 'start_ms': 40, 'keys': [3, 1]}]},
    'overlap_without_cycle': {'deadlock_timeout_ms': 1000, 'step_ms': 200, 'hold_ms': 300, 'sort_keys': False, 'retry': False, 'retry_delay_ms': 50,
                              'txns': [{'name': 'T1', 'start_ms': 0, 'keys': [1, 2, 3]}, {'name': 'T2', 'start_ms': 50, 'keys': [3, 4]}]},
    'timer_before_cycle': {'deadlock_timeout_ms': 200, 'step_ms': 300, 'hold_ms': 0, 'sort_keys': False, 'retry': False, 'retry_delay_ms': 50,
                           'txns': [{'name': 'T1', 'start_ms': 0, 'keys': [1, 2]}, {'name': 'T2', 'start_ms': 50, 'keys': [2, 9, 1]}]},
    'four_batches_unsorted': {'deadlock_timeout_ms': 1000, 'step_ms': 100, 'hold_ms': 50, 'sort_keys': False, 'retry': True, 'retry_delay_ms': 50,
                              'txns': [{'name': 'T1', 'start_ms': 0, 'keys': [5, 3, 1, 4]}, {'name': 'T2', 'start_ms': 10, 'keys': [1, 2, 5]},
                                       {'name': 'T3', 'start_ms': 20, 'keys': [4, 2, 3]}, {'name': 'T4', 'start_ms': 30, 'keys': [2, 6, 4]}]},
    'four_batches_sorted': {'deadlock_timeout_ms': 1000, 'step_ms': 100, 'hold_ms': 50, 'sort_keys': True, 'retry': True, 'retry_delay_ms': 50,
                            'txns': [{'name': 'T1', 'start_ms': 0, 'keys': [5, 3, 1, 4]}, {'name': 'T2', 'start_ms': 10, 'keys': [1, 2, 5]},
                                     {'name': 'T3', 'start_ms': 20, 'keys': [4, 2, 3]}, {'name': 'T4', 'start_ms': 30, 'keys': [2, 6, 4]}]},
}


def validate(cfg):
    for k in ('deadlock_timeout_ms', 'step_ms', 'hold_ms', 'retry_delay_ms'):
        v = cfg[k]
        if not isinstance(v, int) or v < 0 or v > 600000:
            raise ValueError(f'{k} must be a whole number from 0 to 600000')
    if cfg['deadlock_timeout_ms'] < 1:
        raise ValueError('deadlock_timeout_ms must be at least 1')
    txns = cfg['txns']
    if not 1 <= len(txns) <= 6:
        raise ValueError('between 1 and 6 transactions')
    names = set()
    for t in txns:
        if t['name'] in names:
            raise ValueError('transaction names must be unique')
        names.add(t['name'])
        if not t['keys'] or len(t['keys']) > 12 or len(set(t['keys'])) != len(t['keys']):
            raise ValueError(f"{t['name']}: 1 to 12 distinct row ids")
        if any(not isinstance(k, int) or k < 0 or k > 999999 for k in t['keys']):
            raise ValueError(f"{t['name']}: row ids are whole numbers")
        if not isinstance(t['start_ms'], int) or not 0 <= t['start_ms'] <= 600000:
            raise ValueError(f"{t['name']}: start must be 0 to 600000 ms")


def _run(cfg):
    """Discrete-event loop. A check event carries the wait start, so a stale check is ignored."""
    cfg = copy.deepcopy(cfg)
    validate(cfg)
    T = cfg['deadlock_timeout_ms']
    txs = []
    for i, t in enumerate(cfg['txns']):
        keys = sorted(t['keys']) if cfg['sort_keys'] else list(t['keys'])
        txs.append({'i': i, 'name': t['name'], 'keys': keys, 'start': t['start_ms'], 'pos': 0, 'held': [], 'state': 'pending',
                    'waiting_for': None, 'wait_since': None, 'attempt': 1, 'wait_ms': 0, 'finish': None, 'aborts': 0, 'outcome': None})
    holder, queue, events, trace = {}, {}, [], []
    seq = [0]
    stats = {'checks': 0, 'checks_without_cycle': 0, 'max_waiting': 0}

    def push(t, kind, i, attempt, extra=None):
        seq[0] += 1
        events.append((t, seq[0], kind, i, attempt, extra))

    def log(t, i, event, row=None, detail=''):
        trace.append({'t_ms': t, 'txn': txs[i]['name'], 'event': event, 'row': row, 'detail': detail})

    def next_step(t, i):
        tx = txs[i]
        tx['pos'] += 1
        if tx['pos'] < len(tx['keys']):
            push(t + cfg['step_ms'], 'request', i, tx['attempt'])
        else:
            push(t + cfg['hold_ms'], 'commit', i, tx['attempt'])

    def cycle_from(i):
        path, cur, seen = [], i, set()
        while True:
            tx = txs[cur]
            if tx['state'] != 'waiting':
                return None
            row = tx['waiting_for']
            h = holder.get(row)
            if h is None:
                return None
            path.append(f"{tx['name']} waits for row {row} held by {txs[h]['name']}")
            if h == i:
                return path
            if h in seen:
                return None
            seen.add(h)
            cur = h

    def release(t, i, why):
        tx = txs[i]
        rows, tx['held'] = tx['held'], []
        for row in rows:
            del holder[row]
            q = queue.get(row, [])
            if q:
                j = q.pop(0)
                w = txs[j]
                holder[row] = j
                w['held'].append(row)
                waited = t - w['wait_since']
                w['wait_ms'] += waited
                log(t, j, 'granted', row, f"waited {waited} ms; row released by {tx['name']} ({why})")
                w['state'], w['waiting_for'], w['wait_since'] = 'running', None, None
                next_step(t, j)

    for tx in txs:
        push(tx['start'], 'request', tx['i'], 1)
    guard = 0
    while events:
        guard += 1
        if guard > 20000:
            raise RuntimeError('simulation did not finish')
        events.sort(key=lambda e: (e[0], e[1]))
        t, _, kind, i, attempt, extra = events.pop(0)
        tx = txs[i]
        if attempt != tx['attempt'] or tx['state'] in ('committed', 'failed'):
            continue
        if kind == 'request':
            if tx['state'] in ('pending', 'retry'):
                tx['state'] = 'running'
                log(t, i, 'begin', None, f"attempt {tx['attempt']}; lock order {' '.join(map(str, tx['keys']))}")
            row = tx['keys'][tx['pos']]
            h = holder.get(row)
            if h is None:
                holder[row] = i
                tx['held'].append(row)
                log(t, i, 'locked', row)
                next_step(t, i)
            else:
                tx['state'], tx['waiting_for'], tx['wait_since'] = 'waiting', row, t
                queue.setdefault(row, []).append(i)
                log(t, i, 'waits', row, f"held by {txs[h]['name']}; deadlock check due at {t + T} ms")
                push(t + T, 'check', i, tx['attempt'], t)
                stats['max_waiting'] = max(stats['max_waiting'], sum(1 for x in txs if x['state'] == 'waiting'))
        elif kind == 'check':
            if tx['state'] != 'waiting' or tx['wait_since'] != extra:
                continue
            stats['checks'] += 1
            cyc = cycle_from(i)
            if cyc is None:
                stats['checks_without_cycle'] += 1
                log(t, i, 'check: no cycle', tx['waiting_for'], 'keeps waiting; this wait is not checked again')
                continue
            row = tx['waiting_for']
            queue[row].remove(i)
            tx['wait_ms'] += t - tx['wait_since']
            tx['aborts'] += 1
            log(t, i, 'deadlock: aborted (40P01)', row, '; '.join(cyc))
            tx['state'], tx['waiting_for'], tx['wait_since'] = 'aborting', None, None
            release(t, i, 'abort')
            if cfg['retry'] and tx['aborts'] <= 3:
                tx['attempt'] += 1
                tx['pos'] = 0
                tx['state'] = 'retry'
                push(t + cfg['retry_delay_ms'], 'request', i, tx['attempt'])
                log(t, i, 'retry scheduled', None, f"whole transaction again at {t + cfg['retry_delay_ms']} ms")
            else:
                tx['state'], tx['outcome'], tx['finish'] = 'failed', 'aborted', t
        elif kind == 'commit':
            tx['state'], tx['outcome'], tx['finish'] = 'committed', 'committed', t
            log(t, i, 'commit', None, 'releases rows ' + ' '.join(map(str, tx['held'])))
            release(t, i, 'commit')
    stuck = [x['name'] for x in txs if x['state'] not in ('committed', 'failed')]
    return txs, trace, stats, stuck


def run(cfg):
    txs, trace, stats, stuck = _run(cfg)
    rows = [{'txn': x['name'], 'lock_order': ' '.join(map(str, x['keys'])), 'outcome': x['outcome'] or 'waiting forever',
             'attempts': x['attempt'], 'deadlock_aborts': x['aborts'], 'wait_ms': x['wait_ms'], 'finished_ms': x['finish']} for x in txs]
    metrics = {'committed': sum(1 for x in txs if x['outcome'] == 'committed'),
               'deadlock_aborts': sum(x['aborts'] for x in txs),
               'failed': sum(1 for x in txs if x['outcome'] == 'aborted'),
               'total_wait_ms': sum(x['wait_ms'] for x in txs),
               'finished_ms': max([x['finish'] for x in txs if x['finish'] is not None] or [0]),
               'checks_without_cycle': stats['checks_without_cycle'],
               'max_waiting': stats['max_waiting'],
               'stuck': len(stuck)}
    return {'rows': rows, 'metrics': metrics, 'trace': trace, 'limits': LIMITS}


def run_preset(name):
    return run(PRESETS[name])
