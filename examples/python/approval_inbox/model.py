"""When a human decision arrives before the workflow waits for it. Author: Sandeep Belgavi.

A rule model of five ways to receive an approval for an agent-drafted action, replayed over a timeline.
Standard library only. The interactive lab on aicassindra.com runs a JavaScript port of these rules, and
the site's test checks that both produce identical rows, metrics and trace for every preset.

Timeline lines (minutes; sorted by time, file order breaks ties):
  T preview REQ V          the reviewer can open draft version V of REQ before any wait
  T revise REQ V           the agent replaces the draft of REQ with version V
  T wait REQ V             the workflow waits for a decision on REQ version V (a callback token exists from now)
  T decide REQ V approve   the reviewer submits approve or reject about REQ version V
  T crash                  the worker restarts: process memory is lost, durable stores survive
Fields: policy, duplicates (first or last decision per key wins), deadline (minutes after a wait starts before
it escalates), resubmitAfter (minutes after the wait starts at which a refused reviewer submits again; 0 = never).
Policies:
  drop       accept a decision only while the workflow waits for that request; otherwise 409 and forgotten
  memory     buffer early decisions in process memory and hand them to the wait (lost on a restart)
  inbox_case durable inbox keyed by request only; the wait takes whatever decision is stored
  inbox      durable inbox keyed by request and version; the wait reads only its own version
  token      a callback token is issued at the wait; a decision without one is refused
"""
import json

POLICIES = ('drop', 'memory', 'inbox_case', 'inbox', 'token')
LIMITS = ['A rule model: one workflow per request, instant delivery, no network failures or engine retries.',
          'Temporal and AWS Step Functions behaviour is summarised from their documentation, not run.',
          'Times are synthetic minutes; requests and drafts are invented.']
BASE = {'policy': 'drop', 'duplicates': 'first', 'deadline': 60, 'resubmitAfter': 0}
EARLY = '2 preview R1 1\n4 decide R1 1 approve\n6 wait R1 1'
PRESETS = {
    'early_click_drop': {'fields': dict(BASE), 'events': EARLY},
    'early_click_inbox': {'fields': dict(BASE, policy='inbox'), 'events': EARLY},
    'early_click_crash': {'fields': dict(BASE, policy='memory'), 'events': '2 preview R1 1\n4 decide R1 1 approve\n5 crash\n7 wait R1 1'},
    'revise_after_click': {'fields': dict(BASE, policy='inbox_case'), 'events': '2 preview R1 1\n4 decide R1 1 approve\n5 revise R1 2\n6 wait R1 2'},
    'revise_versioned': {'fields': dict(BASE, policy='inbox'), 'events': '2 preview R1 1\n4 decide R1 1 approve\n5 revise R1 2\n6 wait R1 2\n30 decide R1 2 approve'},
    'token_gated': {'fields': dict(BASE, policy='token', resubmitAfter=14), 'events': EARLY},
    'double_click': {'fields': dict(BASE, policy='inbox'), 'events': '2 preview R1 1\n4 decide R1 1 approve\n4 decide R1 1 reject\n6 wait R1 1'},
    'late_after_deadline': {'fields': dict(BASE, policy='inbox', deadline=9), 'events': '1 wait R1 1\n12 decide R1 1 approve'},
}


def fmt(x):
    s = f'{round(float(x), 3):.3f}'.rstrip('0').rstrip('.')
    return '0' if s in ('-0', '') else s


def parse(text):
    out = []
    lines = [(l.strip(), i + 1) for i, l in enumerate(str(text or '').splitlines())]
    lines = [(l, n) for l, n in lines if l and not l.startswith('#')]
    if not lines:
        raise ValueError('Add at least one timeline line.')
    for line, n in lines:
        p = line.split()
        try:
            t = float(p[0])
        except (ValueError, IndexError):
            raise ValueError(f'Line {n}: start with a time in minutes.')
        if t < 0 or t != t:
            raise ValueError(f'Line {n}: time must be zero or more.')
        k = p[1] if len(p) > 1 else ''
        if k == 'crash' and len(p) == 2:
            out.append({'t': t, 'kind': k, 'line': n})
        elif k in ('preview', 'revise', 'wait') and len(p) == 4 and p[3].isdigit() and int(p[3]) >= 1:
            out.append({'t': t, 'kind': k, 'req': p[2], 'v': int(p[3]), 'line': n})
        elif k == 'decide' and len(p) == 5 and p[3].isdigit() and int(p[3]) >= 1 and p[4] in ('approve', 'reject'):
            out.append({'t': t, 'kind': k, 'req': p[2], 'v': int(p[3]), 'd': p[4], 'line': n})
        else:
            raise ValueError(f'Line {n}: expected T preview|revise|wait REQ V, T decide REQ V approve|reject, or T crash.')
    return sorted(out, key=lambda e: (e['t'], e['line']))


def check(fields):
    f = dict(BASE, **fields)
    if f['policy'] not in POLICIES:
        raise ValueError('Unknown policy.')
    if f['duplicates'] not in ('first', 'last'):
        raise ValueError('Duplicates must be first or last.')
    for k in ('deadline', 'resubmitAfter'):
        v = float(f[k])
        if v != v or v < 0 or v > 100000:
            raise ValueError(f'{k} must be between 0 and 100000 minutes.')
        f[k] = v
    if f['deadline'] <= 0:
        raise ValueError('deadline must be more than 0 minutes.')
    return f


def simulate(fields, events):
    f = check(fields)
    pol = f['policy']
    ev = parse(events)
    trace = [f"Setup: policy {pol}, {f['duplicates']} decision per key wins, deadline {fmt(f['deadline'])} min after the wait starts, "
             f"resubmit after a refusal {'never' if f['resubmitAfter'] == 0 else fmt(f['resubmitAfter']) + ' min after the wait starts'}."]
    rows, waiting, resolved, memory, box_case, box = [], {}, {}, {}, {}, {}
    m = {'submitted': 0, 'applied': 0, 'lost': 0, 'wrongVersion': 0, 'refused': 0, 'staleIgnored': 0,
         'duplicatesIgnored': 0, 'escalated': 0, 'lateIgnored': 0}
    queue = [dict(e) for e in ev]
    seq = [len(queue)]

    def push(e):
        seq[0] += 1
        e['line'] = 10000 + seq[0]
        queue.append(e)
        queue.sort(key=lambda x: (x['t'], x['line']))

    def row(e, result):
        rows.append({'n': len(rows) + 1, 't': fmt(e['t']), 'request': e['req'], 'version': e['v'], 'decision': e['d'], 'result': result})

    def apply(req, vw, vd, d, t, how):
        ok = vw == vd
        resolved[req] = {'decision': d, 'at': t, 'ok': ok}
        waiting.pop(req, None)
        m['applied'] += 1
        if not ok:
            m['wrongVersion'] += 1
        trace.append(f"{fmt(t)} min: {req} proceeds with {d} about version {vd} for the wait on version {vw} ({how})" + ('.' if ok else ': WRONG VERSION.'))

    def store(key, table, d, t):
        if key in table and f['duplicates'] == 'first':
            return False
        table[key] = (d, t)
        return True

    while queue:
        e = queue.pop(0)
        t, k = e['t'], e['kind']
        if k == 'preview':
            trace.append(f"{fmt(t)} min: the reviewer opens {e['req']} version {e['v']} before the workflow waits.")
        elif k == 'revise':
            trace.append(f"{fmt(t)} min: the agent replaces {e['req']} with version {e['v']}; decisions about older versions no longer describe the draft.")
        elif k == 'crash':
            lost = sum(len(x) for x in memory.values())
            memory.clear()
            m['lost'] += lost
            for r in rows:
                if r['result'] == 'buffered in memory':
                    r['result'] = 'lost in restart'
            trace.append(f"{fmt(t)} min: worker restarts; {lost} decision(s) held in process memory are lost, durable stores survive.")
        elif k == 'deadline':
            req = e['req']
            if req in waiting and waiting[req]['started'] == e['started']:
                waiting.pop(req)
                resolved[req] = {'decision': 'escalated', 'at': t, 'ok': None}
                m['escalated'] += 1
                trace.append(f"{fmt(t)} min: no usable decision reached the wait on {req}; it escalates to a supervisor.")
        elif k == 'wait':
            req, v = e['req'], e['v']
            if req in resolved:
                continue
            waiting[req] = {'v': v, 'started': t}
            push({'t': t + f['deadline'], 'kind': 'deadline', 'req': req, 'started': t})
            trace.append(f"{fmt(t)} min: the workflow waits for a decision on {req} version {v}" + ('; a callback token is issued now.' if pol == 'token' else '.'))
            if pol == 'token' and any(r['request'] == req and r['result'].startswith('refused') for r in rows) and f['resubmitAfter'] > 0:
                last = [r for r in rows if r['request'] == req and r['result'].startswith('refused')][-1]
                push({'t': t + f['resubmitAfter'], 'kind': 'decide', 'req': req, 'v': last['version'], 'd': last['decision'], 'resubmit': True})
            if pol == 'memory' and memory.get(req):
                vd, d, _ = memory[req].pop(0)
                for r in rows:
                    if r['request'] == req and r['result'] == 'buffered in memory':
                        r['result'] = 'applied from memory'
                        break
                apply(req, v, vd, d, t, 'handed over from process memory')
            elif pol == 'inbox_case' and req in box_case:
                d, _, vd = box_case[req]
                apply(req, v, vd, d, t, 'read from the inbox keyed by request only')
            elif pol == 'inbox':
                if (req, v) in box:
                    d, _ = box[(req, v)]
                    apply(req, v, v, d, t, 'read from the versioned inbox')
                else:
                    stale = sorted(kv[1] for kv in box if kv[0] == req)
                    if stale:
                        m['staleIgnored'] += len(stale)
                        trace.append(f"{fmt(t)} min: the inbox holds decisions on {req} for version(s) {', '.join(map(str, stale))}, not {v}; they are kept for audit and not applied.")
        elif k == 'decide':
            req, v, d = e['req'], e['v'], e['d']
            m['submitted'] += 1
            tag = ' (resubmitted)' if e.get('resubmit') else ''
            if req in resolved:
                m['lateIgnored'] += 1
                row(e, 'ignored: request already resolved')
                trace.append(f"{fmt(t)} min: {d} on {req} version {v}{tag} arrives after the request was resolved ({resolved[req]['decision']}); recorded for audit only.")
                continue
            if req in waiting:
                vw = waiting[req]['v']
                if pol == 'inbox':
                    if not store((req, v), box, d, t):
                        m['duplicatesIgnored'] += 1
                        row(e, 'ignored: already decided')
                        trace.append(f"{fmt(t)} min: a decision on {req} version {v} already exists; the first one stands.")
                        continue
                    if v != vw:
                        m['staleIgnored'] += 1
                        row(e, 'recorded, wrong version')
                        trace.append(f"{fmt(t)} min: {d} on {req} version {v} is recorded but the wait is for version {vw}; not applied.")
                        continue
                    row(e, 'applied')
                    apply(req, vw, v, d, t, 'versioned inbox')
                elif pol == 'inbox_case':
                    store(req, box_case, d, t)
                    row(e, 'applied')
                    apply(req, vw, v, d, t, 'inbox keyed by request only')
                else:
                    row(e, 'applied')
                    apply(req, vw, v, d, t, {'drop': 'live handler', 'memory': 'live handler', 'token': 'callback token'}[pol] + (', resubmitted' if e.get('resubmit') else ''))
                continue
            if pol == 'drop':
                m['lost'] += 1
                row(e, 'lost: 409, not waiting')
                trace.append(f"{fmt(t)} min: {d} on {req} version {v} arrives before the wait; the handler answers 409 and nothing is stored.")
            elif pol == 'memory':
                memory.setdefault(req, []).append((v, d, t))
                row(e, 'buffered in memory')
                trace.append(f"{fmt(t)} min: {d} on {req} version {v} is held in process memory until the wait starts.")
            elif pol == 'inbox_case':
                prev = box_case.get(req)
                if prev and f['duplicates'] == 'first':
                    m['duplicatesIgnored'] += 1
                    row(e, 'ignored: already decided')
                    trace.append(f"{fmt(t)} min: the inbox already holds a decision for {req}; the first one stands.")
                else:
                    box_case[req] = (d, t, v)
                    row(e, 'stored by request')
                    trace.append(f"{fmt(t)} min: {d} is written to the durable inbox under {req} only; the version it was about is not part of the key.")
            elif pol == 'inbox':
                if store((req, v), box, d, t):
                    row(e, 'stored by request and version')
                    trace.append(f"{fmt(t)} min: {d} is written to the durable inbox under {req} version {v}.")
                else:
                    m['duplicatesIgnored'] += 1
                    row(e, 'ignored: already decided')
                    trace.append(f"{fmt(t)} min: a decision on {req} version {v} already exists; the first one stands.")
            elif pol == 'token':
                m['refused'] += 1
                row(e, 'refused: no token yet')
                trace.append(f"{fmt(t)} min: {d} on {req} version {v} has no callback token to answer; the reviewer is told to try again once the request is open.")
    pending = sorted(waiting)
    verdict = ('unsafe: a decision was applied to a different draft version' if m['wrongVersion'] else
               'lost: a submitted decision never reached the wait' if m['lost'] else
               'refused: the early decision was not resubmitted in time' if m['escalated'] and m['refused'] else
               'escalated: no decision for the awaited version in time' if m['escalated'] else
               'still waiting' if pending else 'every decision reached its own wait')
    first = min((r['at'] for r in resolved.values() if r['decision'] != 'escalated'), default=None)
    outcomes = '; '.join(f"{r} {resolved[r]['decision']}" for r in sorted(resolved)) or 'none'
    metrics = {'verdict': verdict, 'outcomes': outcomes, **m, 'proceededAt': fmt(first) if first is not None else 'never'}
    trace.append(f"Summary: {m['submitted']} submitted, {m['applied']} applied, {m['lost']} lost, {m['wrongVersion']} wrong version, {m['refused']} refused, {m['escalated']} escalated. Verdict: {verdict}.")
    return {'rows': rows, 'metrics': metrics, 'trace': trace, 'limits': LIMITS}


def run_preset(name, **over):
    p = PRESETS[name]
    fields = dict(p['fields'])
    events = over.pop('events', p['events'])
    fields.update(over)
    return simulate(fields, events)


if __name__ == '__main__':
    print(json.dumps({k: run_preset(k)['metrics'] for k in PRESETS}, indent=2))
