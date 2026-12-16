"""Criticality-aware load shedding for a service shared by people and agents.
Author: Sandeep Belgavi.

One backend admits up to `capacity` requests per second. Three traffic classes arrive:
- staff: people using the help-desk screens (CRITICAL);
- live agent: an agent answering a customer who is waiting in chat (CRITICAL, inherited);
- background agent: an agent sweeping old cases (SHEDDABLE_PLUS).

Policies compared:
- 'fifo': no criticality; when demand exceeds capacity every class loses the same share.
- 'criticality': the backend rejects a criticality only after rejecting all lower ones.
Agent clients may retry a rejected request on the next second (`retries`), and may run
the client-side adaptive throttle from the Google SRE book (reject locally with probability
max(0, (requests - K * accepts) / (requests + 1)) over a sliding window).
Deterministic: fractional demand is carried between seconds, and the throttle's
probability is applied as an expected fraction, not a random draw.
"""
from collections import deque

LEVELS = {'CRITICAL_PLUS': 3, 'CRITICAL': 2, 'SHEDDABLE_PLUS': 1, 'SHEDDABLE': 0}
CLASSES = [('staff', 'CRITICAL'), ('live_agent', 'CRITICAL'), ('background_agent', 'SHEDDABLE_PLUS')]


def simulate(capacity=100.0, staff=70.0, live=10.0, background=50.0, seconds=60, policy='criticality',
             retries=0, throttle=False, k=2.0, window=10):
    if policy not in ('fifo', 'criticality'):
        raise ValueError('policy must be fifo or criticality')
    if min(capacity, staff, live, background) < 0 or seconds < 1 or retries < 0 or k < 1:
        raise ValueError('rates must be non-negative, seconds >= 1, retries >= 0, k >= 1')
    base = {'staff': staff, 'live_agent': live, 'background_agent': background}
    pending_retry = {c: [0.0] * (retries + 1) for c, _ in CLASSES}  # by attempt number
    hist = {c: deque(maxlen=window) for c, _ in CLASSES}  # (requests, accepts) per second, agents only
    tot = {c: {'new': 0.0, 'sent': 0.0, 'accepted': 0.0, 'rejected': 0.0, 'local': 0.0, 'gave_up': 0.0} for c, _ in CLASSES}
    for _ in range(seconds):
        offered, attempted = {}, {}
        for c, _crit in CLASSES:
            new = base[c]
            tot[c]['new'] += new
            attempts = new + sum(pending_retry[c][1:])
            attempted[c] = attempts
            if throttle and c != 'staff':
                req = sum(r for r, a in hist[c]); acc = sum(a for r, a in hist[c])
                p = max(0.0, (req - k * acc) / (req + 1))
                local = attempts * p
                tot[c]['local'] += local
                attempts -= local
            offered[c] = attempts
        # admission
        admitted = {}
        if policy == 'fifo':
            total = sum(offered.values())
            share = 1.0 if total <= capacity else capacity / total
            admitted = {c: offered[c] * share for c in offered}
        else:
            room = capacity
            for level in sorted(set(LEVELS[crit] for _, crit in CLASSES), reverse=True):
                group = [c for c, crit in CLASSES if LEVELS[crit] == level]
                want = sum(offered[c] for c in group)
                share = 1.0 if want <= room else (room / want if want else 0)
                for c in group:
                    admitted[c] = offered[c] * share
                room -= sum(admitted[c] for c in group)
        # bookkeeping and retries
        for c, _crit in CLASSES:
            rej = offered[c] - admitted[c]
            tot[c]['sent'] += offered[c]; tot[c]['accepted'] += admitted[c]; tot[c]['rejected'] += rej
            if c != 'staff':
                # the SRE book counts every request the application attempted, including local rejections
                hist[c].append((attempted[c], admitted[c]))
            nxt = [0.0] * (retries + 1)
            if c != 'staff' and retries:
                # rejected requests retry next second until attempts are used up
                # every attempt that did not succeed (rejected by the backend or locally) is retried
                failed = 1 - (admitted[c] / attempted[c] if attempted[c] else 0)
                waves = [base[c]] + pending_retry[c][1:]
                for i, w in enumerate(waves):
                    if i + 1 <= retries:
                        nxt[i + 1] += w * failed
                    else:
                        tot[c]['gave_up'] += w * failed
            elif c != 'staff':
                tot[c]['gave_up'] += rej
            pending_retry[c] = nxt
    out = {}
    for c, crit in CLASSES:
        t = tot[c]
        out[c] = {'criticality': crit, 'new_per_s': base[c], 'sent_per_s': round(t['sent'] / seconds, 1),
                  'accepted_per_s': round(t['accepted'] / seconds, 1),
                  'rejected_pct_of_sent': round(100 * t['rejected'] / t['sent'], 1) if t['sent'] else 0.0,
                  'local_throttle_per_s': round(t['local'] / seconds, 1),
                  'gave_up_per_s': round(t['gave_up'] / seconds, 1)}
    out['backend_load_per_s'] = round(sum(tot[c]['sent'] for c, _ in CLASSES) / seconds, 1)
    return out


if __name__ == '__main__':
    for label, kw in [('fifo', {'policy': 'fifo'}), ('criticality', {}),
                      ('fifo + 3 agent retries', {'policy': 'fifo', 'retries': 3}),
                      ('criticality + 3 agent retries', {'retries': 3}),
                      ('criticality + retries + client throttle', {'retries': 3, 'throttle': True})]:
        r = simulate(**kw)
        print(f"{label:40} backend sees {r['backend_load_per_s']:6}/s  " + '  '.join(
            f"{c}: sent {r[c]['sent_per_s']} ok {r[c]['accepted_per_s']} rejected {r[c]['rejected_pct_of_sent']}%" for c, _ in CLASSES))
