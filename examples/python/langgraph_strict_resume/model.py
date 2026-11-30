"""Rule model of LangGraph interrupt resume in 1.2.19 and 1.2.20, lenient and strict. Author: Sandeep Belgavi.

It encodes the rules measured with live_probe.py (recorded_1.2.19.json, recorded_1.2.20.json)
and described in langgraph PRs 9574 and 9589. The interactive lab uses the same rules.
Client lines: "start", "resume q1=yes", "resume q1=yes q2=no", "resume {}", "resume yes",
"resume other=yes" (an id the graph never issued). q1 and q2 mean the id the client was
shown with question 1 or 2. Standard library only; it does not import langgraph.
"""

QUESTIONS = {'sequential': [('review', 'Approve the refund?'), ('review', 'Send the apology email?')],
             'parallel': [('refund', 'Approve the refund?'), ('email', 'Send the apology email?')]}


def iid(version, graph, qi):
    task = QUESTIONS[graph][qi][0]
    if graph == 'sequential' and version == '1.2.20' and qi == 1:
        return f'{task}#1'          # second interrupt of the task: hashes the answer count
    return task                    # namespace hash (all interrupts of a task share it in 1.2.19)


def parse(text):
    out = []
    for n, raw in enumerate(str(text).splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith('#'):
            continue
        if line == 'start':
            out.append(('start', None)); continue
        p = line.split()
        if p[0] != 'resume' or len(p) < 2:
            raise ValueError(f'Line {n}: expected "start" or "resume ..."')
        if p[1:] == ['{}']:
            out.append(('map', {})); continue
        if len(p) == 2 and '=' not in p[1]:
            out.append(('bare', p[1])); continue
        mp = {}
        for part in p[1:]:
            if '=' not in part:
                raise ValueError(f'Line {n}: mix of bare value and map entries')
            k, v = part.split('=', 1)
            if not k or not v:
                raise ValueError(f'Line {n}: empty key or value')
            mp[k] = v
        out.append(('map', mp))
    if not out:
        raise ValueError('Enter at least one client line')
    if len(out) > 40:
        raise ValueError('At most 40 client lines')
    return out


def run(version, strict, graph, client):
    if version not in ('1.2.19', '1.2.20') or strict not in ('off', 'on') or graph not in QUESTIONS:
        raise ValueError('version must be 1.2.19 or 1.2.20, strict off or on, graph sequential or parallel')
    steps = parse(client)
    enforce = strict == 'on' and version == '1.2.20'
    answered, shown, started = {}, {}, False
    rows, m = [], {'applied': 0, 'misapplied': 0, 'ignored': 0, 'refused': 0, 'errors': 0}
    trace = [f'Setup: langgraph {version}, strict resume {strict}' + (' (ignored: 1.2.19 has no strict mode)' if strict == 'on' and version == '1.2.19' else '') +
             f', {graph} graph; {len(steps)} client lines.']

    def pending():
        if not started:
            return []
        if graph == 'sequential':
            return [qi for qi in (0, 1) if qi not in answered][:1]
        return [qi for qi in (0, 1) if qi not in answered]

    def show():
        for qi in pending():
            shown.setdefault(f'q{qi + 1}', iid(version, graph, qi))

    def label(qi):
        return f'question {qi + 1} ({QUESTIONS[graph][qi][1]})'

    for n, (kind, arg) in enumerate(steps, 1):
        before = pending()
        if kind == 'start':
            if started:
                raise ValueError(f'Line {n}: the run already started')
            started = True
            show()
            rows.append({'step': n, 'client': 'start', 'outcome': 'paused', 'applied_to': '-', 'pending_after': ', '.join(f'q{q + 1}' for q in pending())})
            trace.append(f'{n}. start: the graph pauses on ' + ' and '.join(f'{label(q)} with id {iid(version, graph, q)}' for q in pending()) + '.')
            continue
        if not started:
            raise ValueError(f'Line {n}: start the run first')
        text = 'resume ' + ('{}' if kind == 'map' and not arg else (arg if kind == 'bare' else ' '.join(f'{k}={v}' for k, v in arg.items())))
        outcome, applied = None, []
        if kind == 'bare':
            if len(before) > 1:
                if enforce:
                    outcome = 'refused: ambiguous'; m['refused'] += 1
                else:
                    outcome = 'RuntimeError: several interrupts pending'; m['errors'] += 1
            elif len(before) == 1:
                answered[before[0]] = arg; applied.append((before[0], None)); outcome = 'applied'
            else:
                outcome = 'accepted: nothing pending'
        else:
            ids = {}
            for ref, v in arg.items():
                if ref in ('q1', 'q2'):
                    if ref not in shown:
                        raise ValueError(f'Line {n}: {ref} has not been shown yet')
                    ids[shown[ref]] = (ref, v)
                else:
                    ids['other:' + ref] = (ref, v)
            pend_ids = {iid(version, graph, q): q for q in before}
            if enforce and not arg:
                outcome = 'refused: empty_map'; m['refused'] += 1
            elif enforce and any(i not in pend_ids for i in ids):
                outcome = 'refused: not_pending'; m['refused'] += 1
            else:
                for q in before:
                    qid = iid(version, graph, q)
                    if qid in ids:
                        ref, v = ids[qid]
                    elif graph == 'sequential' and version == '1.2.20' and q == 1 and 'review' in ids:
                        ref, v = ids['review']           # 1.2.20 fallback: the task's first id answers its next interrupt
                    else:
                        continue
                    answered[q] = v; applied.append((q, ref))
                    if graph == 'sequential':
                        break
                outcome = 'applied' if applied else 'ignored: graph pauses again'
                if not applied:
                    m['ignored'] += 1
        for q, ref in applied:
            m['applied'] += 1
            if ref is not None and ref != f'q{q + 1}':
                m['misapplied'] += 1
        show()
        rows.append({'step': n, 'client': text, 'outcome': outcome, 'applied_to': ', '.join(f'q{q + 1}={answered[q]}' for q, _ in applied) or '-',
                     'pending_after': ', '.join(f'q{q + 1}' for q in pending()) or 'none'})
        why = ''
        if outcome.startswith('refused'):
            why = ' Strict mode raised UnknownInterruptError before writing anything.'
        elif outcome.startswith('ignored'):
            why = ' The named id is not pending, so the task reruns to its interrupt and pauses on the same question, with no error.'
        for q, ref in applied:
            if ref is not None and ref != f'q{q + 1}':
                why += f' The answer the client meant for {ref} was taken as the answer to {label(q)}.'
        trace.append(f'{n}. {text}: {outcome}.' + why)
    m['completed'] = 'yes' if started and not pending() else 'no'
    m['answers'] = ', '.join(f'q{q + 1}={answered[q]}' for q in sorted(answered)) or '-'
    m['verdict'] = 'wrong answer applied' if m['misapplied'] else ('answer dropped silently' if m['ignored'] else 'consistent')
    trace.append(f'Result: {m["applied"]} answers applied, {m["misapplied"]} to the wrong question, {m["ignored"]} silently ignored, {m["refused"]} refused, {m["errors"]} errors; run complete: {m["completed"]}.')
    return {'rows': rows, 'metrics': m, 'trace': trace}


RETRY = 'start\nresume q1=yes\nresume q1=yes'
PRESETS = {
    'retry119': dict(version='1.2.19', strict='off', graph='sequential', client=RETRY),
    'retry120': dict(version='1.2.20', strict='off', graph='sequential', client=RETRY),
    'retrystrict': dict(version='1.2.20', strict='on', graph='sequential', client=RETRY + '\nresume q2=no'),
    'strict119': dict(version='1.2.19', strict='on', graph='sequential', client=RETRY),
    'emptymap': dict(version='1.2.20', strict='on', graph='sequential', client='start\nresume {}\nresume q1=yes'),
    'ambiguous': dict(version='1.2.20', strict='on', graph='parallel', client='start\nresume yes\nresume q1=yes q2=no'),
    'unknown': dict(version='1.2.20', strict='off', graph='sequential', client='start\nresume other=yes\nresume q1=yes\nresume q2=no'),
}


def preset(name, **over):
    p = dict(PRESETS[name], **over)
    return run(p['version'], p['strict'], p['graph'], p['client'])
