"""Deterministic model of coordinated omission in a load test. Author: Sandeep Belgavi.

A server answers each request in `service_ms`, except during one stall window, when
every request waits until the stall ends. A load generator wants `rate` requests per
second for `duration_s` seconds over `connections` connections (closed loop: each
connection sends its next request only after the previous answer).

Two ways to record latency from the same run:
- "measured from send": from the moment the request was actually sent (what a naive
  closed-loop tool records).
- "corrected": the same samples plus the waits that skipped requests would have seen,
  back-filled at the expected interval (HdrHistogram's recordValueWithExpectedInterval).
  An open-loop generator that sends on schedule needs no correction.

Standard library only.
"""
from math import ceil


def percentile(values, p):
    """Nearest-rank percentile, p in (0, 100]."""
    if not values:
        return 0.0
    s = sorted(values)
    k = max(1, ceil(p / 100 * len(s)))
    return s[k - 1]


def simulate(rate=100, duration_s=10, connections=1, service_ms=2.0, stall_at_s=5.0, stall_ms=1000.0, mode='closed'):
    """Return per-request records for one run.

    mode 'closed': each connection waits for its answer, then sends the next request at
    its scheduled time or immediately if it is already late.
    mode 'open': requests are sent on schedule regardless of earlier answers (one
    request per scheduled slot, unlimited concurrency at the client).
    """
    if rate <= 0 or duration_s <= 0 or connections < 1 or service_ms <= 0 or stall_ms < 0:
        raise ValueError('rate, duration, connections and service time must be positive')
    if mode not in ('closed', 'open'):
        raise ValueError('mode must be closed or open')
    interval = 1000.0 / rate * connections          # per-connection schedule gap, ms
    stall_start, stall_end = stall_at_s * 1000.0, stall_at_s * 1000.0 + stall_ms
    end = duration_s * 1000.0

    def answer(sent):
        start = stall_end if stall_start <= sent < stall_end else sent
        return start + service_ms

    records = []
    if mode == 'open':
        n = int(round(rate * duration_s))
        gap = 1000.0 / rate
        for i in range(n):
            t = i * gap
            records.append({'scheduled': t, 'sent': t, 'done': answer(t)})
        return records
    for c in range(connections):
        offset = c * (1000.0 / rate)
        i, free_at = 0, 0.0
        while True:
            scheduled = offset + i * interval
            if scheduled >= end:
                break
            sent = max(scheduled, free_at)
            if sent >= end:
                break
            done = answer(sent)
            records.append({'scheduled': scheduled, 'sent': sent, 'done': done})
            free_at = done
            i += 1
            # A closed-loop tool that never catches up skips the slots it missed.
            if sent > scheduled:
                i = max(i, int((sent - offset) // interval) + 1)
    return records


def backfill(latencies, expected_interval):
    """HdrHistogram-style correction: for a latency L longer than the expected interval,
    also record L - I, L - 2I, ... down to I, the waits the skipped requests would have seen."""
    out = []
    for lat in latencies:
        out.append(lat)
        missing = lat - expected_interval
        while missing >= expected_interval:
            out.append(missing)
            missing -= expected_interval
    return out


def summarize(records, rate, duration_s, connections=1):
    from_send = [r['done'] - r['sent'] for r in records]
    from_schedule = backfill(from_send, 1000.0 / rate * connections)
    intended = int(round(rate * duration_s))
    return {
        'requests_sent': len(records), 'requests_intended': intended, 'missing': intended - len(records),
        'from_send': {p: round(percentile(from_send, p), 3) for p in (50, 99, 99.9)} | {'max': round(max(from_send), 3)},
        'corrected': {p: round(percentile(from_schedule, p), 3) for p in (50, 99, 99.9)} | {'max': round(max(from_schedule), 3)},
        'slower_than_100ms_from_send': sum(1 for x in from_send if x > 100),
        'slower_than_100ms_corrected': sum(1 for x in from_schedule if x > 100),
    }


if __name__ == '__main__':
    for label, kw in [('closed loop, 1 connection', {'mode': 'closed', 'connections': 1}),
                      ('closed loop, 10 connections', {'mode': 'closed', 'connections': 10}),
                      ('open loop (scheduled sends)', {'mode': 'open'})]:
        recs = simulate(**kw)
        s = summarize(recs, 100, 10, kw.get('connections', 1) if kw['mode'] == 'closed' else 10**9)
        print(f"{label:30} sent {s['requests_sent']:5} of {s['requests_intended']}  "
              f"p50/p99/p99.9/max from send {s['from_send'][50]}/{s['from_send'][99]}/{s['from_send'][99.9]}/{s['from_send']['max']} ms  "
              f"corrected {s['corrected'][50]}/{s['corrected'][99]}/{s['corrected'][99.9]}/{s['corrected']['max']} ms")
