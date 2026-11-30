"""Snowflake-style ID generators on a wall clock that steps back. Author: Sandeep Belgavi.

An original teaching model in whole milliseconds. Each worker packs (timestamp, sequence) and
issues requests in arrival order. Only worker 0's wall clock steps back by step_back_ms at real
time step_at_ms. Four strategies decide what happens when the wall clock is behind the last
timestamp used, or when the sequence for one millisecond is exhausted:

  ignore  - use the wall clock as it is; reset the sequence whenever the millisecond changes
  refuse  - reject requests while the wall clock is behind the last timestamp
  wait    - hold requests until the wall clock passes the last timestamp
  logical - use max(wall, last); on exhaustion borrow the next millisecond (runs ahead)

The browser lab (labs/_shared/daily-20261110-model.js) implements the same rules; its tests
compare both outputs preset by preset.
"""

STRATEGIES = ('ignore', 'refuse', 'wait', 'logical')
LIMITS = ('Rule model in whole milliseconds; requests arrive evenly and are served one at a time per worker; '
          'issuing an ID takes no time; only worker 0 has a clock step; no persistence across restarts. '
          'Real generators differ in how they wait and what they log.')
BASE = {'duration_ms': 2000, 'rate_per_ms': 4, 'workers': 1, 'seq_bits': 12, 'step_at_ms': 1000,
        'step_back_ms': 300, 'strategy': 'ignore'}
PRESETS = {
    'step_back_ignore': {},
    'step_back_refuse': {'strategy': 'refuse'},
    'step_back_wait': {'strategy': 'wait'},
    'step_back_logical': {'strategy': 'logical'},
    'small_step_logical': {'strategy': 'logical', 'step_back_ms': 5},
    'sequence_exhaustion_wait': {'seq_bits': 2, 'rate_per_ms': 6, 'step_back_ms': 0, 'strategy': 'wait'},
    'sequence_exhaustion_logical': {'seq_bits': 2, 'rate_per_ms': 6, 'step_back_ms': 0, 'strategy': 'logical'},
    'four_workers_ignore': {'workers': 4, 'rate_per_ms': 8, 'strategy': 'ignore'},
    'no_step_ignore': {'step_back_ms': 0},
}


def _int(f, k, lo, hi):
    v = f[k]
    if isinstance(v, str):
        v = v.strip()
        if not v.lstrip('-').isdigit():
            raise ValueError(f'{k} must be a whole number')
        v = int(v)
    if isinstance(v, bool) or not isinstance(v, (int, float)) or v != int(v):
        raise ValueError(f'{k} must be a whole number')
    v = int(v)
    if v < lo or v > hi:
        raise ValueError(f'{k} must be between {lo} and {hi}')
    return v


def validate(fields):
    f = dict(BASE, **fields)
    p = {'duration_ms': _int(f, 'duration_ms', 10, 60000), 'rate_per_ms': _int(f, 'rate_per_ms', 1, 64),
         'workers': _int(f, 'workers', 1, 16), 'seq_bits': _int(f, 'seq_bits', 1, 22),
         'step_at_ms': _int(f, 'step_at_ms', 0, 60000), 'step_back_ms': _int(f, 'step_back_ms', 0, 60000)}
    if f['strategy'] not in STRATEGIES:
        raise ValueError('strategy must be one of ' + ', '.join(STRATEGIES))
    p['strategy'] = f['strategy']
    if p['step_at_ms'] >= p['duration_ms']:
        raise ValueError('step_at_ms must be before the end of the run')
    if p['duration_ms'] * p['rate_per_ms'] > 400000:
        raise ValueError('duration_ms x rate_per_ms must be at most 400,000 requests')
    return p


def run(fields):
    p = validate(fields)
    D, T0, W = p['step_back_ms'], p['step_at_ms'], p['workers']
    cap = 1 << p['seq_bits']

    def wall(w, r):
        return r - D if (w == 0 and r >= T0) else r

    def first_real_with_wall_at_least(w, x, now):
        """Earliest real time >= now at which this worker's wall clock reads at least x."""
        if w != 0 or D == 0:
            return max(now, x)
        if now < T0 and x < T0:
            return max(now, x)
        return max(now, T0, x + D)

    trace, rows = [], []
    m = {'issued': 0, 'duplicates': 0, 'refused': 0, 'requests_waited': 0, 'total_wait_ms': 0, 'max_wait_ms': 0,
         'max_lead_ms': 0, 'out_of_order': 0, 'sequence_exhausted': 0, 'last_finish_ms': 0}
    if D:
        trace.append({'t_ms': T0, 'worker': 0, 'event': 'clock step', 'detail': f'wall clock of worker 0 moves back {D} ms'})
    notes = {'dup': False, 'refuse': False, 'wait': False, 'exhaust': False, 'lead': False, 'order': False}
    for w in range(W):
        last, seq, now = -1, 0, 0
        issued = set()
        prev_id = None
        st = {'worker': w, 'requests': 0, 'issued': 0, 'duplicates': 0, 'refused': 0, 'waited': 0, 'max_wait_ms': 0, 'max_lead_ms': 0}
        k = 0
        for r in range(p['duration_ms']):
            for j in range(p['rate_per_ms']):
                if k % W != w:
                    k += 1
                    continue
                k += 1
                st['requests'] += 1
                now = max(now, r)
                ts = wall(w, now)
                if ts < last:
                    if p['strategy'] == 'refuse':
                        st['refused'] += 1
                        if not notes['refuse']:
                            notes['refuse'] = True
                            trace.append({'t_ms': now, 'worker': w, 'event': 'refused', 'detail': f'wall {ts} is behind last timestamp {last}; the request is rejected'})
                        continue
                    if p['strategy'] == 'wait':
                        nxt = first_real_with_wall_at_least(w, last, now)
                        if not notes['wait']:
                            notes['wait'] = True
                            trace.append({'t_ms': now, 'worker': w, 'event': 'waiting', 'detail': f'wall {ts} is behind {last}; hold until real time {nxt}'})
                        now = nxt
                        ts = wall(w, now)
                    if p['strategy'] == 'logical':
                        ts = last
                if ts == last:
                    seq += 1
                    if seq >= cap:
                        m['sequence_exhausted'] += 1
                        if p['strategy'] == 'logical':
                            ts, seq = last + 1, 0
                            if not notes['exhaust']:
                                notes['exhaust'] = True
                                trace.append({'t_ms': now, 'worker': w, 'event': 'sequence exhausted', 'detail': f'{cap} IDs used in timestamp {last}; borrow timestamp {ts}'})
                        else:
                            nxt = first_real_with_wall_at_least(w, last + 1, now)
                            if not notes['exhaust']:
                                notes['exhaust'] = True
                                trace.append({'t_ms': now, 'worker': w, 'event': 'sequence exhausted', 'detail': f'{cap} IDs used in timestamp {last}; wait until real time {nxt}'})
                            now = nxt
                            ts = wall(w, now)
                            seq = 0
                else:
                    seq = 0
                last = ts
                ident = ts * cap + seq
                wait_ms = now - r
                if wait_ms:
                    st['waited'] += 1
                    m['total_wait_ms'] += wait_ms
                    st['max_wait_ms'] = max(st['max_wait_ms'], wait_ms)
                lead = ts - wall(w, now)
                if lead > st['max_lead_ms']:
                    st['max_lead_ms'] = lead
                    if lead >= 10 and not notes['lead']:
                        notes['lead'] = True
                        trace.append({'t_ms': now, 'worker': w, 'event': 'ahead of the clock', 'detail': f'timestamp {ts} is {lead} ms ahead of the wall clock'})
                if ident in issued:
                    st['duplicates'] += 1
                    if not notes['dup']:
                        notes['dup'] = True
                        trace.append({'t_ms': now, 'worker': w, 'event': 'duplicate', 'detail': f'timestamp {ts} sequence {seq} was already issued'})
                issued.add(ident)
                if prev_id is not None and ident < prev_id:
                    m['out_of_order'] += 1
                    if not notes['order']:
                        notes['order'] = True
                        trace.append({'t_ms': now, 'worker': w, 'event': 'order break', 'detail': f'ID {ident} is smaller than the previous ID {prev_id}'})
                prev_id = ident
                st['issued'] += 1
                m['last_finish_ms'] = max(m['last_finish_ms'], now)
        rows.append(st)
        m['issued'] += st['issued']; m['duplicates'] += st['duplicates']; m['refused'] += st['refused']
        m['requests_waited'] += st['waited']; m['max_wait_ms'] = max(m['max_wait_ms'], st['max_wait_ms'])
        m['max_lead_ms'] = max(m['max_lead_ms'], st['max_lead_ms'])
    trace.sort(key=lambda e: (e['t_ms'], e['worker']))
    trace.append({'t_ms': m['last_finish_ms'], 'worker': None, 'event': 'end',
                  'detail': f"{m['issued']} issued, {m['duplicates']} duplicates, {m['refused']} refused, {m['requests_waited']} waited"})
    return {'rows': rows, 'metrics': m, 'trace': trace, 'limits': LIMITS}


def run_preset(name):
    return run(dict(BASE, **PRESETS[name]))


if __name__ == '__main__':
    for name in PRESETS:
        print(name, run_preset(name)['metrics'])
