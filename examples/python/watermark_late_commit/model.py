"""A rule model of incremental extracts that page by an updated_at watermark. Author: Sandeep Belgavi.

Each change is a transaction with a start time, the updated_at value it wrote and a commit time (whole seconds).
A change becomes visible to an extract that runs at or after its commit. Four strategies are compared:
naive (updated_at > watermark), lookback (updated_at > watermark - L, de-duplicated by change id),
capped (updated_at > watermark, the watermark held one second below the start of the oldest open transaction) and
commit order (every change committed since the previous run, as logical decoding delivers them).
The site's JavaScript port (labs/_shared/daily-20261108-model.js) must agree with this file on every preset.
"""
import re

DIGITS = re.compile('[0-9]+')
STRATEGIES = ('naive', 'lookback', 'capped', 'commit_order')
BASE = {'strategy': 'naive', 'every': 30, 'lookback': 0, 'horizon': 180}
LATE = 'A 10 10 75\nB 40 40 41'
PRESETS = {
    'late_commit_naive': {'fields': dict(BASE), 'events': LATE},
    'late_commit_lookback_short': {'fields': dict(BASE, strategy='lookback', lookback=30), 'events': LATE},
    'late_commit_lookback_long': {'fields': dict(BASE, strategy='lookback', lookback=60), 'events': LATE},
    'late_commit_capped': {'fields': dict(BASE, strategy='capped'), 'events': LATE},
    'late_commit_commit_order': {'fields': dict(BASE, strategy='commit_order'), 'events': LATE},
    'idle_transaction_capped': {'fields': dict(BASE, strategy='capped', horizon=300),
                                'events': 'A 10 10 75\nB 40 40 41\nC 70 70 71\nD 100 100 101\nIDLE 5 5 290'},
    'app_clock_stamp_capped': {'fields': dict(BASE, strategy='capped'), 'events': 'A 50 20 55\nB 30 30 31'},
    'short_transactions_naive': {'fields': dict(BASE), 'events': 'A 10 10 11\nB 40 40 41\nC 70 70 71\nD 100 100 101'},
}
RULES = {'every': (1, 3600), 'lookback': (0, 100000), 'horizon': (1, 100000)}


def parse(text):
    out, seen = [], set()
    for n, raw in enumerate(str(text or '').splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith('#'):
            continue
        p = line.split()
        if len(p) != 4 or not all(DIGITS.fullmatch(x) for x in p[1:]):
            raise ValueError(f'Line {n}: expected ID START STAMP COMMIT in whole seconds, for example A 10 10 75.')
        cid, start, stamp, commit = p[0], int(p[1]), int(p[2]), int(p[3])
        if cid in seen:
            raise ValueError(f'Line {n}: change id {cid} is used twice.')
        if commit < start or max(start, stamp, commit) > 100000:
            raise ValueError(f'Line {n}: COMMIT must not be before START, and times are at most 100000.')
        seen.add(cid)
        out.append({'id': cid, 'start': start, 'stamp': stamp, 'commit': commit, 'line': n})
    if not out:
        raise ValueError('Add at least one change.')
    return out


def check(fields):
    f = dict(BASE, **fields)
    if f['strategy'] not in STRATEGIES:
        raise ValueError('strategy must be naive, lookback, capped or commit_order.')
    for k, (lo, hi) in RULES.items():
        v = f[k]
        if isinstance(v, bool) or not isinstance(v, (int, float)) or v != int(v) or v < lo or v > hi:
            raise ValueError(f'{k} must be a whole number from {lo} to {hi}.')
        f[k] = int(v)
    return f


def run(fields, events):
    f = check(fields)
    changes = parse(events)
    s, every, L, H = f['strategy'], f['every'], f['lookback'], f['horizon']
    trace = [f'Setup: {len(changes)} change(s), strategy {s}, extract every {every} s until {H} s'
             + (f', lookback {L} s' if s == 'lookback' else '') + '.']
    first, copies = {}, {c['id']: 0 for c in changes}
    wm, prev = None, -1
    reads = 0
    for x in range(every, H + 1, every):
        visible = [c for c in changes if c['commit'] <= x]
        open_ = [c for c in changes if c['start'] <= x < c['commit']]
        if s == 'commit_order':
            got = sorted((c for c in visible if c['commit'] > prev), key=lambda c: (c['commit'], c['line']))
        elif s == 'naive':
            got = [c for c in visible if wm is None or c['stamp'] > wm]
        elif s == 'lookback':
            got = [c for c in visible if wm is None or c['stamp'] > wm - L]
        else:
            got = [c for c in visible if wm is None or c['stamp'] > wm]
        if s != 'commit_order':
            got.sort(key=lambda c: (c['stamp'], c['line']))
        reads += len(got)
        new = []
        for c in got:
            copies[c['id']] += 1
            if c['id'] not in first:
                first[c['id']] = x
                new.append(c['id'])
        before = wm
        if s != 'commit_order' and got:
            top = max(c['stamp'] for c in got)
            wm = top if wm is None else max(wm, top)
        if s == 'capped' and open_:
            cap = min(c['start'] for c in open_) - 1
            if wm is None or cap < wm:
                wm = cap if before is None else max(before, cap)
        prev = x
        dup = [c['id'] for c in got if c['id'] not in new]
        trace.append(f'{x} s extract: read {len(got)} ({", ".join(c["id"] for c in got) or "none"}); new {", ".join(new) or "none"}'
                     + (f'; again {", ".join(dup)}' if dup else '')
                     + (f'; open {", ".join(c["id"] for c in open_)}' if open_ else '')
                     + ('' if s == 'commit_order' else f'; watermark {"unset" if wm is None else wm}'))
    rows = []
    for c in changes:
        got_at = first.get(c['id'])
        if got_at is None:
            result = 'never delivered' if c['commit'] <= H - every else 'not yet due'
        else:
            result = 'delivered' + (f', read {copies[c["id"]]} times' if copies[c['id']] > 1 else '')
        rows.append({'n': len(rows) + 1, 'id': c['id'], 'start': c['start'], 'stamp': c['stamp'], 'commit': c['commit'],
                     'deliveredAt': '-' if got_at is None else got_at,
                     'latency': '-' if got_at is None else got_at - c['commit'], 'result': result})
    missed = sum(1 for r in rows if r['result'] == 'never delivered')
    delivered = sum(1 for r in rows if r['deliveredAt'] != '-')
    dups = reads - delivered
    lat = [r['latency'] for r in rows if r['latency'] != '-']
    verdict = (f'{missed} committed change(s) were never delivered' if missed else
               'every committed change was delivered' + (f', with {dups} repeated read(s)' if dups else ' exactly once'))
    metrics = {'verdict': verdict, 'delivered': delivered, 'missed': missed, 'repeatedReads': dups, 'rowsRead': reads,
               'maxLatency': max(lat) if lat else '-', 'finalWatermark': '-' if s == 'commit_order' else ('unset' if wm is None else wm)}
    trace.append(f'Summary: {delivered} delivered, {missed} never delivered, {dups} repeated read(s), {reads} rows read. Verdict: {verdict}.')
    return {'rows': rows, 'metrics': metrics, 'trace': trace}


def run_preset(name, **over):
    p = PRESETS[name]
    fields = dict(p['fields'], **{k: v for k, v in over.items() if k != 'events'})
    return run(fields, over.get('events', p['events']))
