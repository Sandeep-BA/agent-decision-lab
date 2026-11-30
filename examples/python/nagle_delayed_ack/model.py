"""Nagle's algorithm meets delayed ACK: a write-write-read timeline. Author: Sandeep Belgavi.

A discrete-event rule model of one request and response over an established TCP connection.
Standard library only. The interactive lab on aicassindra.com runs a JavaScript port of these rules, and the
site's test checks that both produce identical rows, metrics and trace for every preset.

Events: client application writes, one per line "T BYTES" (milliseconds, bytes); the request is complete when
every written byte has arrived, and the server then answers at once with one response that carries the ACK.
Sender (field nagle): on = Nagle (RFC 896, RFC 9293 section 3.7.4): a segment smaller than the MSS waits while
sent data is unacknowledged; off = TCP_NODELAY; cork = hold everything below one MSS until the last write.
Receiver: ACK at once on every ackEvery-th full-sized segment, otherwise start a delayed-ACK timer (RFC 1122
section 4.2.3.2); quickack = ACK every segment at once.
"""
import json

LIMITS = ['A rule model, not a TCP stack: no loss, retransmission, congestion window or receive window, a fixed one-way delay and instant application processing.',
          'Linux uses a 40 ms minimum delayed-ACK timer and adapts it per connection; RFC 1122 allows up to 500 ms; other systems use other values.',
          'On Windows 11 loopback the companion probe did not reproduce the stall, so the numbers here come from the model.']
BASE = {'nagle': 'on', 'delack': 40, 'ackEvery': 2, 'oneWay': 0.25, 'mss': 1448, 'response': 200, 'quickack': 'off'}
PRESETS = {
    'write_write_read': {'fields': dict(BASE), 'events': '0 40\n0 60'},
    'nodelay': {'fields': dict(BASE, nagle='off'), 'events': '0 40\n0 60'},
    'coalesced': {'fields': dict(BASE), 'events': '0 100'},
    'cork': {'fields': dict(BASE, nagle='cork'), 'events': '0 40\n0 60'},
    'quickack_server': {'fields': dict(BASE, quickack='on'), 'events': '0 40\n0 60'},
    'delack_200': {'fields': dict(BASE, delack=200), 'events': '0 40\n0 60'},
    'large_body': {'fields': dict(BASE), 'events': '0 40\n0 3000'},
    'wan': {'fields': dict(BASE, oneWay=40), 'events': '0 40\n0 60'},
}


def fmt(x):
    s = f'{round(float(x), 3):.3f}'.rstrip('0').rstrip('.')
    return '0' if s in ('-0', '') else s


def parse(text):
    lines = [(l.strip(), i + 1) for i, l in enumerate(str(text or '').splitlines())]
    lines = [(l, n) for l, n in lines if l and not l.startswith('#')]
    if not lines:
        raise ValueError('Add at least one write.')
    out = []
    for line, n in lines:
        p = line.split()
        if len(p) != 2 or not p[1].isdigit():
            raise ValueError(f'Line {n}: expected TIME_MS BYTES, for example 0 40.')
        try:
            t = float(p[0])
        except ValueError:
            raise ValueError(f'Line {n}: time must be a number of milliseconds.')
        b = int(p[1])
        if t < 0 or t != t or t > 1e6 or b < 1 or b > 10 ** 7:
            raise ValueError(f'Line {n}: time 0 to 1000000 ms and bytes 1 to 10000000.')
        out.append((t, b, n))
    return sorted(out, key=lambda x: (x[0], x[2]))


def check(fields):
    f = dict(BASE, **fields)
    if f['nagle'] not in ('on', 'off', 'cork') or f['quickack'] not in ('on', 'off'):
        raise ValueError('nagle must be on, off or cork and quickack on or off.')
    rules = {'delack': (0.001, 1000), 'oneWay': (0, 10000), 'mss': (64, 65495), 'ackEvery': (1, 16), 'response': (1, 10 ** 7)}
    for k, (lo, hi) in rules.items():
        v = float(f[k])
        if v != v or v < lo or v > hi:
            raise ValueError(f'{k} must be between {fmt(lo)} and {fmt(hi)}.')
        f[k] = v
    for k in ('mss', 'ackEvery', 'response'):
        if f[k] != int(f[k]):
            raise ValueError(f'{k} must be a whole number.')
        f[k] = int(f[k])
    return f


def simulate(fields, events):
    f = check(fields)
    writes = parse(events)
    mss, d, delack, every, mode, quick = f['mss'], f['oneWay'], f['delack'], f['ackEvery'], f['nagle'], f['quickack'] == 'on'
    total = sum(w[1] for w in writes)
    mode_txt = {'on': 'Nagle on', 'off': 'TCP_NODELAY', 'cork': 'corked until the last write'}[mode]
    trace = [f"Setup: {len(writes)} write(s), {total} request bytes, {mode_txt}, MSS {mss} B, one-way delay {fmt(d)} ms, "
             f"delayed ACK {fmt(delack)} ms, ACK every {every} full segment(s), quick ACK {f['quickack']}, response {f['response']} B."]
    rows = []
    st = {'buf': 0, 'sent': 0, 'acked': 0, 'wi': 0, 'recv': 0, 'full': 0, 'timer': None}
    arrivals = []
    seq = [0]

    def seg(t, direction, size, kind):
        rows.append({'n': len(rows) + 1, 'sentAt': fmt(t), 'arrivesAt': fmt(t + d), 'direction': direction, 'bytes': size, 'kind': kind})

    def arrive(t, kind, val):
        seq[0] += 1
        arrivals.append((t, seq[0], kind, val))

    def send_ready(t):
        while st['buf'] > 0:
            size = min(st['buf'], mss)
            if mode == 'cork' and st['wi'] < len(writes) and size < mss:
                trace.append(f"{fmt(t)} ms client: holds {size} B while corked; more writes are coming.")
                return
            if mode == 'on' and size < mss and st['sent'] > st['acked']:
                trace.append(f"{fmt(t)} ms client: holds {size} B (Nagle: below one MSS while {st['sent'] - st['acked']} B are unacknowledged).")
                return
            st['buf'] -= size
            st['sent'] += size
            why = 'full-sized segment' if size == mss else {'on': 'nothing unacknowledged', 'off': 'TCP_NODELAY sends at once', 'cork': 'last write done, cork released'}[mode]
            seg(t, 'client to server', size, 'data')
            arrive(t + d, 'data', size)
            trace.append(f"{fmt(t)} ms client: sends {size} B ({why}).")

    done = None
    complete_at = None
    for _ in range(100000):
        cand = []
        if st['wi'] < len(writes):
            cand.append((writes[st['wi']][0], 0, 0))
        if arrivals:
            a = min(arrivals)
            cand.append((a[0], 1, a[1]))
        if st['timer'] is not None:
            cand.append((st['timer'], 2, 0))
        if not cand:
            break
        t, kind, _ = min(cand)
        if kind == 0:
            b = writes[st['wi']][1]
            st['wi'] += 1
            st['buf'] += b
            trace.append(f"{fmt(t)} ms client: application writes {b} B.")
            send_ready(t)
            continue
        if kind == 2:
            st['timer'] = None
            st['full'] = 0
            seg(t, 'server to client', 0, 'ACK (timer)')
            arrive(t + d, 'ack', st['recv'])
            trace.append(f"{fmt(t)} ms server: delayed-ACK timer fires; sends a pure ACK for {st['recv']} B.")
            continue
        a = min(arrivals)
        arrivals.remove(a)
        _, _, ak, val = a
        if ak == 'data':
            st['recv'] += val
            if val == mss:
                st['full'] += 1
            trace.append(f"{fmt(t)} ms server: receives {val} B ({st['recv']} of {total}).")
            if st['recv'] >= total:
                complete_at = t
                st['timer'] = None
                st['full'] = 0
                seg(t, 'server to client', f['response'], 'response + ACK')
                arrive(t + d, 'response', st['recv'])
                trace.append(f"{fmt(t)} ms server: request complete; sends the {f['response']} B response, which carries the ACK.")
            elif quick or st['full'] >= every:
                st['timer'] = None
                st['full'] = 0
                seg(t, 'server to client', 0, 'ACK (immediate)')
                arrive(t + d, 'ack', st['recv'])
                trace.append(f"{fmt(t)} ms server: ACKs at once ({'quick ACK' if quick else str(every) + ' full-sized segment(s) unacknowledged'}).")
            elif st['timer'] is None:
                st['timer'] = t + delack
                trace.append(f"{fmt(t)} ms server: request incomplete and nothing to send; delays the ACK until {fmt(st['timer'])} ms.")
        else:
            st['acked'] = max(st['acked'], val)
            if ak == 'response':
                done = t
                trace.append(f"{fmt(t)} ms client: response arrives; read() returns.")
                break
            trace.append(f"{fmt(t)} ms client: ACK for {st['acked']} B arrives.")
            send_ready(t)
    if done is None:
        raise ValueError('The exchange did not complete.')
    first, last = writes[0][0], writes[-1][0]
    latency = done - first
    ideal = (last - first) + 2 * d
    stall = latency - ideal
    pure = sum(1 for r in rows if r['kind'].startswith('ACK'))
    verdict = 'stall: the second write waited for a delayed ACK' if stall >= 0.5 * delack and stall > 0 else 'no delayed-ACK stall'
    metrics = {'verdict': verdict, 'latencyMs': fmt(latency), 'noHoldLatencyMs': fmt(ideal), 'stallMs': fmt(stall),
               'requestCompleteAtMs': fmt(complete_at), 'clientSegments': sum(1 for r in rows if r['direction'] == 'client to server'), 'pureAcks': pure}
    trace.append(f"Summary: response after {fmt(latency)} ms against {fmt(ideal)} ms without any hold; {pure} pure ACK segment(s). Verdict: {verdict}.")
    return {'rows': rows, 'metrics': metrics, 'trace': trace, 'limits': LIMITS}


def run_preset(name, **over):
    p = PRESETS[name]
    fields = dict(p['fields'])
    events = over.pop('events', p['events'])
    fields.update(over)
    return simulate(fields, events)


if __name__ == '__main__':
    print(json.dumps({k: run_preset(k)['metrics'] for k in PRESETS}, indent=2))
