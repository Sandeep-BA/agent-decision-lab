"""Snapshots of an agent's case view, and what a projection change does to them. Author: Sandeep Belgavi.

A help-desk case at Belgavi's Book Store is an append-only event stream. The agent reads a case view folded
from it. Snapshots make the fold cheap; a changed fold function makes old snapshots wrong. Standard library only.
"""
import hashlib, json

EVENT_TYPES = ('CaseOpened', 'NoteAdded', 'ReturnReceived', 'RefundRequested', 'RefundIssued', 'CaseClosed')


def make_stream(n=1000):
    """Deterministic synthetic stream for CASE-4127: one return, one refund requested early and issued late."""
    ev = [{'seq': 1, 'type': 'CaseOpened', 'order': 'BK-1001'}]
    for s in range(2, n + 1):
        if s == 120:
            ev.append({'seq': s, 'type': 'ReturnReceived', 'item': 'BK-1001-2'})
        elif s == 121:
            ev.append({'seq': s, 'type': 'RefundRequested', 'refund': 'RF-77', 'paise': 49900})
        elif s == 940:
            ev.append({'seq': s, 'type': 'RefundIssued', 'refund': 'RF-77', 'paise': 49900})
        else:
            ev.append({'seq': s, 'type': 'NoteAdded', 'by': ('Jenya', 'Geetha', 'Tanishka')[s % 3]})
    return ev


def fold_v1(state, e):
    """Projection version 1: status, notes and refunded total."""
    s = dict(state) if state else {'status': 'open', 'notes': 0, 'refunded_paise': 0}
    if e['type'] == 'NoteAdded':
        s['notes'] += 1
    elif e['type'] == 'RefundIssued':
        s['refunded_paise'] += e['paise']
    elif e['type'] == 'CaseClosed':
        s['status'] = 'closed'
    return s


def fold_v2(state, e):
    """Projection version 2 adds pending_refunds, which the agent checks before offering a refund."""
    s = fold_v1(state, e)
    s['pending_refunds'] = list((state or {}).get('pending_refunds', []))
    if e['type'] == 'RefundRequested':
        s['pending_refunds'].append(e['refund'])
    elif e['type'] == 'RefundIssued' and e['refund'] in s['pending_refunds']:
        s['pending_refunds'].remove(e['refund'])
    return s


FOLDS = {1: fold_v1, 2: fold_v2}


def replay(events, version, start=None, upto=None):
    st, read = (dict(start['state']) if start else None), 0
    for e in events:
        if start and e['seq'] <= start['last_seq']:
            continue
        if upto is not None and e['seq'] > upto:
            break
        st = FOLDS[version](st, e)
        read += 1
    return st, read


def state_hash(state):
    return hashlib.sha256(json.dumps(state, sort_keys=True).encode()).hexdigest()[:16]


def take_snapshot(events, version, upto):
    st, _ = replay(events, version, upto=upto)
    return {'projection_version': version, 'last_seq': upto, 'state': st, 'state_hash': state_hash(st)}


def load_naive(events, snap, version):
    """Load the latest snapshot whatever produced it, then fold the tail with the current code."""
    st, read = replay(events, version, start=snap)
    st.setdefault('pending_refunds', [])
    return st, read


def load_checked(events, snap, version):
    """Use the snapshot only if it was produced by the same projection version; otherwise rebuild."""
    if snap and snap['projection_version'] == version and state_hash(snap['state']) == snap['state_hash']:
        st, read = replay(events, version, start=snap)
        return st, read, 'snapshot used'
    st, read = replay(events, version)
    return st, read, 'rebuilt: snapshot from projection version %s' % (snap['projection_version'] if snap else 'none')


def equivalence_cuts(events, version, every=100):
    """Replay-equivalence test: snapshot at every cut, fold the tail, compare with a full replay."""
    full, _ = replay(events, version)
    bad = [c for c in range(every, len(events), every)
           if replay(events, version, start=take_snapshot(events, version, c))[0] != full]
    return bad


def scenario():
    ev = make_stream(1000)
    snap_v1 = take_snapshot(ev, 1, upto=900)  # written before the release of projection version 2
    at = 930  # the agent reads the case after release, before RF-77 is issued at seq 940
    tail = [e for e in ev if e['seq'] <= at]
    full_v2, full_read = replay(tail, 2)
    naive, naive_read = load_naive(tail, snap_v1, 2)
    checked, checked_read, how = load_checked(tail, snap_v1, 2)
    snap_v2 = take_snapshot(ev, 2, upto=900)
    checked2, checked2_read, how2 = load_checked(tail, snap_v2, 2)
    return {
        'events_in_stream_at_read': at,
        'full_replay': {'events_read': full_read, 'pending_refunds': full_v2['pending_refunds']},
        'naive_v1_snapshot_plus_tail': {'events_read': naive_read, 'pending_refunds': naive['pending_refunds'],
                                        'agent_would_offer_refund_again': not naive['pending_refunds']},
        'checked_with_v1_snapshot': {'events_read': checked_read, 'how': how, 'pending_refunds': checked['pending_refunds']},
        'checked_with_v2_snapshot': {'events_read': checked2_read, 'how': how2, 'pending_refunds': checked2['pending_refunds']},
        'equivalence_failures_v2_every_100': equivalence_cuts(ev, 2),
        'v1_snapshot_cuts_that_mislead_at_read': [c for c in range(100, at, 100)
                                                  if load_naive(tail, take_snapshot(tail, 1, c), 2)[0] != full_v2],
    }


if __name__ == '__main__':
    print(json.dumps(scenario(), indent=2))
