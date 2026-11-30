"""Deterministic model of a PostgreSQL job queue: plain FOR UPDATE, SKIP LOCKED, and leases. Author: Sandeep Belgavi.

The same rules drive the interactive lab on aicassindra.com. Presets 1 to 5 reproduce what the
live probe (live_probe.py) measured on PostgreSQL 18.4; the others are model predictions.
Timeline lines: "<ms> <worker> claim|done|crash". Standard library only.
"""

MODES = ('plain', 'skip', 'lease')


def parse(timeline):
    out = []
    for n, raw in enumerate(str(timeline).splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith('#'):
            continue
        p = line.split()
        if len(p) != 3 or not p[0].isdigit() or p[2] not in ('claim', 'done', 'crash'):
            raise ValueError(f'Line {n}: expected "<ms> <worker> claim|done|crash"')
        if int(p[0]) > 600000:
            raise ValueError(f'Line {n}: time must be at most 600000 ms')
        out.append((int(p[0]), p[1], p[2], len(out)))
    if not out:
        raise ValueError('Enter at least one event')
    if len(out) > 200:
        raise ValueError('At most 200 events')
    return sorted(out, key=lambda e: (e[0], e[3]))


def run(mode, jobs, lease_ms, max_attempts, guard, timeline):
    if mode not in MODES:
        raise ValueError('mode must be plain, skip or lease')
    if guard not in ('guarded', 'blind'):
        raise ValueError('finish check must be guarded or blind')
    for name, v, lo, hi in (('jobs', jobs, 1, 20), ('lease_ms', lease_ms, 100, 600000), ('max_attempts', max_attempts, 1, 10)):
        if not isinstance(v, int) or isinstance(v, bool) or not lo <= v <= hi:
            raise ValueError(f'{name} must be an integer from {lo} to {hi}')
    events = parse(timeline)
    J = [{'id': i, 'status': 'queued', 'attempts': 0, 'lock': None, 'owner': None, 'lease': None, 'workers_done': []} for i in range(1, jobs + 1)]
    W = {}  # worker -> {'job': id or None, 'attempt': n, 'blocked_on': id or None, 'since': ms}
    rows, completion = [], []
    m = {'done': 0, 'dead': 0, 'wait_ms': 0, 'rejected_finishes': 0, 'empty_claims': 0}
    trace = [f'Setup: mode {mode}, {jobs} jobs, lease {lease_ms} ms, max attempts {max_attempts}, finish check {guard}; {len(events)} events.']

    def worker(w):
        return W.setdefault(w, {'job': None, 'attempt': 0, 'blocked_on': None, 'since': 0})

    def lock_scan(w, t):
        """Transaction-held claim: first queued row in id order."""
        for j in J:
            if j['status'] != 'queued':
                continue
            if j['lock'] is None:
                j['lock'] = w
                return ('got', j)
            if j['lock'] == w:
                continue
            if mode == 'skip':
                continue
            return ('block', j)
        return ('empty', None)

    def wake(t):
        for w, s in sorted(W.items()):
            if s['blocked_on'] is not None:
                j = next(x for x in J if x['id'] == s['blocked_on'])
                if j['lock'] is None:
                    s['blocked_on'] = None
                    res, got = lock_scan(w, t)
                    waited = t - s['since']
                    m['wait_ms'] += waited
                    if res == 'got':
                        s['job'], s['attempt'] = got['id'], 1
                        rows.append({'ms': t, 'worker': w, 'action': 'claim (resumed)', 'job': got['id'], 'result': f'got job {got["id"]} after waiting {waited} ms'})
                        trace.append(f'{t} ms: {w} stops waiting after {waited} ms; job {j["id"]} no longer matches, so it locks the next queued row, job {got["id"]}.')
                    elif res == 'block':
                        s['blocked_on'], s['since'] = got['id'], t
                        rows.append({'ms': t, 'worker': w, 'action': 'claim (resumed)', 'job': got['id'], 'result': 'waits again'})
                    else:
                        m['empty_claims'] += 1
                        rows.append({'ms': t, 'worker': w, 'action': 'claim (resumed)', 'job': '-', 'result': 'no row'})

    for t, w, act, _ in events:
        s = worker(w)
        if s['blocked_on'] is not None:
            rows.append({'ms': t, 'worker': w, 'action': act, 'job': s['blocked_on'], 'result': 'ignored: still waiting for a lock'})
            trace.append(f'{t} ms: {w} is still blocked on job {s["blocked_on"]}, so its {act} cannot run yet.')
            continue
        if act == 'claim':
            if s['job'] is not None:
                raise ValueError(f'{t} ms: {w} already holds job {s["job"]}; finish or crash first')
            if mode in ('plain', 'skip'):
                res, j = lock_scan(w, t)
                if res == 'got':
                    s['job'], s['attempt'] = j['id'], 1
                    rows.append({'ms': t, 'worker': w, 'action': 'claim', 'job': j['id'], 'result': 'locked in open transaction'})
                    trace.append(f'{t} ms: {w} locks job {j["id"]} inside its transaction; status stays queued until commit.')
                elif res == 'block':
                    s['blocked_on'], s['since'] = j['id'], t
                    rows.append({'ms': t, 'worker': w, 'action': 'claim', 'job': j['id'], 'result': f'waits for {j["lock"]}'})
                    trace.append(f'{t} ms: {w} wants job {j["id"]}, which {j["lock"]} has locked; plain FOR UPDATE waits.')
                else:
                    m['empty_claims'] += 1
                    rows.append({'ms': t, 'worker': w, 'action': 'claim', 'job': '-', 'result': 'no row'})
                    trace.append(f'{t} ms: {w} finds no claimable row' + (' (all queued rows are locked and skipped).' if mode == 'skip' else '.'))
            else:
                got = None
                for j in J:
                    expired = j['status'] == 'running' and j['lease'] < t
                    if expired and j['attempts'] >= max_attempts:
                        j['status'], j['owner'] = 'dead', None
                        m['dead'] += 1
                        trace.append(f'{t} ms: job {j["id"]} used {j["attempts"]} attempts and its lease expired; moved to dead.')
                        continue
                    if j['status'] == 'queued' or expired:
                        got = j
                        break
                if got is None:
                    m['empty_claims'] += 1
                    rows.append({'ms': t, 'worker': w, 'action': 'claim', 'job': '-', 'result': 'no row'})
                    trace.append(f'{t} ms: {w} finds nothing claimable; running jobs still hold their leases.')
                else:
                    prev = got['owner']
                    got.update(status='running', attempts=got['attempts'] + 1, owner=w, lease=t + lease_ms)
                    s['job'], s['attempt'] = got['id'], got['attempts']
                    note = f', taking over from {prev}' if prev and prev != w else ''
                    rows.append({'ms': t, 'worker': w, 'action': 'claim', 'job': got['id'], 'result': f'attempt {got["attempts"]}, lease until {got["lease"]} ms{note}'})
                    trace.append(f'{t} ms: {w} claims job {got["id"]} (attempt {got["attempts"]}) and commits; lease until {got["lease"]} ms{note}.')
        elif act == 'done':
            if s['job'] is None:
                raise ValueError(f'{t} ms: {w} holds no job')
            j = next(x for x in J if x['id'] == s['job'])
            j['workers_done'].append(w)
            if mode in ('plain', 'skip'):
                j['status'], j['lock'] = 'done', None
                m['done'] += 1
                completion.append(j['id'])
                rows.append({'ms': t, 'worker': w, 'action': 'done', 'job': j['id'], 'result': 'committed'})
                trace.append(f'{t} ms: {w} marks job {j["id"]} done and commits, releasing the lock.')
                s['job'] = None
                wake(t)
            else:
                owns = j['owner'] == w and j['attempts'] == s['attempt'] and j['status'] == 'running'
                if guard == 'guarded' and not owns:
                    m['rejected_finishes'] += 1
                    rows.append({'ms': t, 'worker': w, 'action': 'done', 'job': j['id'], 'result': 'rejected: 0 rows, lease lost'})
                    trace.append(f'{t} ms: {w} tries to finish job {j["id"]} attempt {s["attempt"]}, but the job now belongs to {j["owner"] or "nobody"}; the guarded UPDATE matches 0 rows.')
                else:
                    if j['status'] != 'done':
                        m['done'] += 1
                        completion.append(j['id'])
                    j['status'], j['lease'] = 'done', None
                    rows.append({'ms': t, 'worker': w, 'action': 'done', 'job': j['id'], 'result': 'updated 1 row' + ('' if owns else ' although the lease was lost')})
                    trace.append(f'{t} ms: {w} marks job {j["id"]} done' + ('.' if owns else f' with a blind UPDATE, although {j["owner"]} owns it now.'))
                s['job'] = None
        else:  # crash
            if s['job'] is None:
                raise ValueError(f'{t} ms: {w} holds no job')
            j = next(x for x in J if x['id'] == s['job'])
            if mode in ('plain', 'skip'):
                j['lock'] = None
                rows.append({'ms': t, 'worker': w, 'action': 'crash', 'job': j['id'], 'result': 'transaction rolled back; job queued again'})
                trace.append(f'{t} ms: {w} dies; its transaction rolls back and job {j["id"]} is claimable at once.')
                s['job'] = None
                wake(t)
            else:
                rows.append({'ms': t, 'worker': w, 'action': 'crash', 'job': j['id'], 'result': f'job stays running until {j["lease"]} ms'})
                trace.append(f'{t} ms: {w} dies holding job {j["id"]}; nobody can claim it until its lease expires at {j["lease"]} ms.')
                s['job'] = None
    end = events[-1][0]
    held = {s['job'] for s in W.values() if s['job'] is not None}
    m['still_waiting'] = sum(1 for s in W.values() if s['blocked_on'] is not None)
    m['queued_left'] = sum(1 for j in J if j['status'] == 'queued')
    m['orphaned_running'] = sum(1 for j in J if j['status'] == 'running' and j['id'] not in held)
    m['processed_twice'] = sum(1 for j in J if len(j['workers_done']) > 1)
    m['out_of_order'] = sum(1 for a, b in zip(completion, completion[1:]) if b < a)
    m['completion_order'] = ' '.join(map(str, completion)) or '-'
    bad = m['processed_twice'] or m['orphaned_running'] or m['dead']
    m['verdict'] = 'work repeated' if m['processed_twice'] else ('jobs stranded' if m['orphaned_running'] else ('dead-lettered' if m['dead'] else 'consistent'))
    trace.append(f'Result at {end} ms: {m["done"]} done, {m["queued_left"]} queued, {m["orphaned_running"]} running without a live owner, {m["dead"]} dead, {m["processed_twice"]} processed twice; waited {m["wait_ms"]} ms in total.')
    return {'rows': rows, 'metrics': m, 'trace': trace}


PRESETS = {
    'plainwait': dict(mode='plain', jobs=3, lease_ms=30000, max_attempts=3, guard='guarded', timeline='0 A claim\n100 B claim\n1000 A done\n1100 B done'),
    'skip': dict(mode='skip', jobs=3, lease_ms=30000, max_attempts=3, guard='guarded', timeline='0 A claim\n0 B claim\n0 C claim\n0 D claim'),
    'txcrash': dict(mode='skip', jobs=2, lease_ms=30000, max_attempts=3, guard='guarded', timeline='0 A claim\n500 A crash\n600 B claim\n900 B done'),
    'leaseblind': dict(mode='lease', jobs=2, lease_ms=2000, max_attempts=3, guard='blind',
                       timeline='0 w1 claim\n0 w2 claim\n100 w2 done\n200 w2 claim\n2500 w2 claim\n2600 w1 done\n2700 w2 done'),
    'leaseguarded': dict(mode='lease', jobs=2, lease_ms=2000, max_attempts=3, guard='guarded',
                         timeline='0 w1 claim\n0 w2 claim\n100 w2 done\n200 w2 claim\n2500 w2 claim\n2600 w1 done\n2700 w2 done'),
    'leasecrash': dict(mode='lease', jobs=2, lease_ms=5000, max_attempts=3, guard='guarded',
                       timeline='0 A claim\n100 A crash\n200 B claim\n300 B done\n400 B claim\n5200 B claim\n5300 B done'),
    'poison': dict(mode='lease', jobs=2, lease_ms=1000, max_attempts=2, guard='guarded',
                   timeline='0 A claim\n100 A crash\n1200 B claim\n1300 B crash\n2400 C claim\n2500 C done'),
    'order': dict(mode='skip', jobs=6, lease_ms=30000, max_attempts=3, guard='guarded',
                  timeline='0 A claim\n0 B claim\n0 C claim\n100 B done\n100 B claim\n200 C done\n200 C claim\n300 B done\n300 B claim\n400 C done\n600 A done\n700 B done'),
}


def preset(name, **over):
    p = dict(PRESETS[name], **over)
    return run(p['mode'], p['jobs'], p['lease_ms'], p['max_attempts'], p['guard'], p['timeline'])
