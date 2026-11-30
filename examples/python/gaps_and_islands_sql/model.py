"""Gaps and islands over help-desk activity days: a pure model of four SQL methods and a reference.

Author: Sandeep Belgavi. Original teaching model; synthetic data only.

Rows are help-desk events (queue, timestamp in minutes after 2026-10-01T00:00Z). An event's
activity day is the calendar day of its timestamp shifted by a fixed UTC offset. Four methods
assign rows to islands of consecutive days:
  row_number  day - ROW_NUMBER() over the raw rows (breaks when a day has two rows)
  dense_rank  day - DENSE_RANK() over the raw rows
  distinct    day - ROW_NUMBER() over SELECT DISTINCT days
  lag         a new island starts when day - LAG(day) > 1 + tolerance; SUM() of starts is the key
The reference is a plain loop over each queue's sorted distinct days. sql.py runs the same methods in SQLite
and the tests assert that SQL and this model agree. The browser lab ports this file.
"""
import datetime

M32 = 0xFFFFFFFF
MODEL_VERSION = '2026-11-11.1'
START = datetime.date(2026, 10, 1)
QUEUES = ('returns', 'orders', 'catalogue', 'payments')
METHODS = ('row_number', 'dense_rank', 'distinct', 'lag')
TRACE_ROWS = 60
LIMITS = ('One synthetic event stream per queue with a fixed UTC offset; real data has daylight-saving changes, which need '
          'a time zone database, and late-arriving rows. The model reproduces what the SQL methods compute, checked '
          'against SQLite; it does not model query performance or indexes.')


def imul(a, b):
    return (a * b) & M32


def rng(seed):
    """mulberry32, identical to the JavaScript port."""
    state = [seed & M32]

    def nxt():
        a = (state[0] + 0x6D2B79F5) & M32
        state[0] = a
        t = imul(a ^ (a >> 15), 1 | a)
        t = ((t + imul(t ^ (t >> 7), 61 | t)) & M32) ^ t
        return ((t ^ (t >> 14)) & M32) / 4294967296
    return nxt


def randint(r, lo, hi):
    return lo + int(r() * (hi - lo + 1))


def iso(day):
    return (START + datetime.timedelta(days=day)).isoformat()


def events(p):
    """Seeded events: each queue is active on a day with probability p_active."""
    r = rng(p['seed'])
    out = []
    for q in QUEUES[:p['queues']]:
        for d in range(p['days']):
            if r() >= p['p_active']:
                continue
            late = r() < p['late_share']
            hour = randint(r, 20, 23) if late else randint(r, 8, 19)
            out.append((q, d * 1440 + hour * 60 + randint(r, 0, 59)))
            if r() < p['dup_rate']:
                out.append((q, d * 1440 + randint(r, 8, 19) * 60 + randint(r, 0, 59)))
    return out


def day_of(ts, offset):
    return (ts + offset) // 1440


def validate(p):
    for k in ('days', 'queues', 'tolerance', 'offset_min', 'seed'):
        if not isinstance(p.get(k), int) or isinstance(p.get(k), bool):
            raise ValueError(k + ' must be a whole number')
    for k in ('p_active', 'dup_rate', 'late_share'):
        if not isinstance(p.get(k), (int, float)) or isinstance(p.get(k), bool) or not 0 <= p[k] <= 1:
            raise ValueError(k + ' must be between 0 and 1')
    if not 7 <= p['days'] <= 120:
        raise ValueError('days must be between 7 and 120')
    if not 1 <= p['queues'] <= 4:
        raise ValueError('queues must be between 1 and 4')
    if p.get('method') not in METHODS:
        raise ValueError('method must be row_number, dense_rank, distinct or lag')
    if p.get('partition') not in ('yes', 'no'):
        raise ValueError('partition must be yes or no')
    if not 0 <= p['tolerance'] <= 3:
        raise ValueError('tolerance must be between 0 and 3 days')
    if p['tolerance'] and p['method'] != 'lag':
        raise ValueError('a tolerance needs the lag method; the row-number methods only join consecutive days')
    if not -720 <= p['offset_min'] <= 840:
        raise ValueError('offset_min must be between -720 and 840')
    if not 0 <= p['seed'] <= 1000000:
        raise ValueError('seed must be between 0 and 1000000')


def assign(rows, method, tolerance, partition):
    """rows: list of (queue, ts, day). Returns per-row (group, rank_or_flag, key) in the SQL order."""
    part = (lambda q: q) if partition == 'yes' else (lambda q: '*')
    ordered = sorted(rows, key=lambda x: (part(x[0]), x[2], x[1], x[0]))
    out = []
    if method == 'distinct':
        seen, rn = {}, {}
        for q, ts, d in ordered:
            g = part(q)
            if (g, d) not in seen:
                rn[g] = rn.get(g, 0) + 1
                seen[(g, d)] = rn[g]
            out.append((q, ts, d, g, seen[(g, d)], d - seen[(g, d)]))
        return out
    counter, last, flag_sum = {}, {}, {}
    for q, ts, d in ordered:
        g = part(q)
        if method == 'row_number':
            counter[g] = counter.get(g, 0) + 1
            out.append((q, ts, d, g, counter[g], d - counter[g]))
        elif method == 'dense_rank':
            if last.get(g) != d:
                counter[g] = counter.get(g, 0) + 1
            last[g] = d
            out.append((q, ts, d, g, counter[g], d - counter[g]))
        else:
            prev = last.get(g)
            start = 1 if prev is None or d - prev > 1 + tolerance else 0
            flag_sum[g] = flag_sum.get(g, 0) + start
            last[g] = d
            out.append((q, ts, d, g, start, flag_sum[g]))
    return out


def islands_from(assigned):
    found = {}
    for q, ts, d, g, rank, key in assigned:
        isl = found.setdefault((g, key), {'group': g, 'key': key, 'start': d, 'end': d, 'rows': 0, 'days': set()})
        isl['start'], isl['end'] = min(isl['start'], d), max(isl['end'], d)
        isl['rows'] += 1
        isl['days'].add(d)
    out = [{'group': v['group'], 'key': v['key'], 'start': v['start'], 'end': v['end'], 'active_days': len(v['days']), 'rows': v['rows']}
           for v in found.values()]
    return sorted(out, key=lambda x: (x['group'], x['start'], x['end'], x['active_days'], x['rows']))


def reference(rows, tolerance, partition):
    by = {}
    for q, ts, d in rows:
        by.setdefault(q if partition == 'yes' else '*', set()).add(d)
    out = []
    for g in sorted(by):
        days = sorted(by[g])
        s = prev = days[0]
        n = 1
        for d in days[1:]:
            if d - prev > 1 + tolerance:
                out.append({'group': g, 'start': s, 'end': prev, 'active_days': n})
                s, n = d, 0
            prev = d
            n += 1
        out.append({'group': g, 'start': s, 'end': prev, 'active_days': n})
    return out


def run(p):
    validate(p)
    ev = events(p)
    rows = [(q, ts, day_of(ts, p['offset_min'])) for q, ts in ev]
    assigned = assign(rows, p['method'], p['tolerance'], p['partition'])
    got = islands_from(assigned)
    ref = reference(rows, p['tolerance'], 'yes')   # the question is always per queue
    alias = QUEUES[0] if p['partition'] == 'no' and p['queues'] == 1 else '*'
    gkey = lambda x: (alias if x['group'] == '*' else x['group'], x['start'], x['end'])
    ref_keys, got_keys = {gkey(x) for x in ref}, {gkey(x) for x in got}
    moved = sum(1 for q, ts, d in rows if d != ts // 1440)
    dup_rows = len(rows) - len({(q, d) for q, ts, d in rows})
    table = [{'group': 'all queues' if x['group'] == '*' else x['group'], 'start': iso(x['start']), 'end': iso(x['end']), 'span_days': x['end'] - x['start'] + 1,
              'active_days': x['active_days'], 'rows': x['rows'], 'matches_reference': 'yes' if gkey(x) in ref_keys else 'no'} for x in got]
    longest = lambda xs: max((x['end'] - x['start'] + 1 for x in xs), default=0)
    metrics = {'rows': len(rows), 'duplicate_day_rows': dup_rows, 'rows_on_another_day_than_utc': moved,
               'islands_found': len(got), 'reference_islands': len(ref), 'islands_not_in_reference': len(got_keys - ref_keys),
               'reference_islands_missed': len(ref_keys - got_keys), 'longest_run_days': longest(got),
               'reference_longest_run_days': longest(ref), 'correct': 'yes' if got_keys == ref_keys else 'no',
               'reference_islands_by_utc_day': len(reference([(q, ts, ts // 1440) for q, ts, d in rows], p['tolerance'], 'yes'))}
    trace = []
    island_no = {(x['group'], x['key']): i + 1 for i, x in enumerate(got)}
    for i, (q, ts, d, g, rank, key) in enumerate(assigned[:TRACE_ROWS]):
        isl = island_no[(g, key)]
        trace.append({'row': i + 1, 'queue': q, 'utc': iso(ts // 1440) + ' %02d:%02d' % ((ts % 1440) // 60, ts % 60),
                      'day': iso(d), 'rank': rank, 'key': key, 'island': isl})
    trace.append({'row': None, 'queue': None, 'utc': None, 'day': None, 'rank': None, 'key': None, 'island': None,
                  'end': '%d islands, %d in the reference; %s' % (len(got), len(ref), 'matches the reference' if got_keys == ref_keys else 'differs from the reference')})
    return {'rows': table, 'metrics': metrics, 'trace': trace, 'limits': LIMITS}


BASE = {'days': 30, 'queues': 1, 'p_active': 0.75, 'dup_rate': 0.0, 'late_share': 0.0, 'offset_min': 0,
        'method': 'row_number', 'tolerance': 0, 'partition': 'yes', 'seed': 3}
PRESETS = {
    'one_row_per_day': dict(BASE),
    'duplicates_row_number': dict(BASE, dup_rate=0.3),
    'duplicates_dense_rank': dict(BASE, dup_rate=0.3, method='dense_rank'),
    'duplicates_distinct': dict(BASE, dup_rate=0.3, method='distinct'),
    'tolerance_one_day': dict(BASE, method='lag', tolerance=1),
    'local_day_offset': dict(BASE, late_share=0.3, offset_min=330, method='dense_rank'),
    'two_queues_partitioned': dict(BASE, queues=2, method='dense_rank'),
    'two_queues_not_partitioned': dict(BASE, queues=2, method='dense_rank', partition='no'),
    'sparse_quarter': dict(BASE, days=90, p_active=0.4, method='lag'),
}


def run_preset(name):
    return run(dict(PRESETS[name]))
