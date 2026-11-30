"""Per-entity coalescer between a domain event stream and an agent. Author: Sandeep Belgavi.

Deterministic, synthetic clock, standard library only. Run: python example.py
"""
from dataclasses import dataclass, field
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


@dataclass
class Burst:
    first_seen: float
    last_seen: float
    latest_version: int
    count: int = 1
    kinds: set = field(default_factory=set)


def on_event(bursts, entity, version, kind, now):
    b = bursts.get(entity)
    if b is None:
        bursts[entity] = Burst(now, now, version, 1, {kind})
    else:
        b.last_seen, b.count = now, b.count + 1
        b.latest_version = max(b.latest_version, version)
        b.kinds.add(kind)


def due(bursts, now, quiet_s, max_wait_s):
    ready = [e for e, b in bursts.items() if now - b.last_seen >= quiet_s or now - b.first_seen >= max_wait_s]
    return [(e, bursts.pop(e)) for e in sorted(ready)]


def replay(events, quiet_s=None, max_wait_s=None, tick=1.0):
    """Replay (time, entity, version, kind) events; quiet_s None means one wake-up per event."""
    if quiet_s is None:
        return [{'at': t, 'entity': e, 'version': v, 'count': 1, 'kinds': [k]} for t, e, v, k in events]
    bursts, wakes, i = {}, [], 0
    end = events[-1][0] + max(quiet_s, max_wait_s) + tick
    now = 0.0
    while now <= end:
        while i < len(events) and events[i][0] <= now:
            t, e, v, k = events[i]
            on_event(bursts, e, v, k, t)
            i += 1
        for e, b in due(bursts, now, quiet_s, max_wait_s):
            wakes.append({'at': now, 'entity': e, 'version': b.latest_version, 'count': b.count, 'kinds': sorted(b.kinds)})
        now += tick
    return wakes


def send_with_version(current_version, based_on_version):
    """The send tool's precondition: refuse a message based on an older version."""
    if current_version > based_on_version:
        return {'sent': False, 'reason': 'order changed', 'current_version': current_version}
    return {'sent': True}


def summary():
    events = [tuple(e) for e in json.loads((HERE / 'fixtures.json').read_text(encoding='utf-8'))['events']]
    rows = []
    for quiet, cap in [(None, None), (10, 120), (20, 120), (20, 60)]:
        w = replay(events, quiet, cap)
        rows.append({'quiet_s': quiet, 'max_wait_s': cap, 'wakeups': len(w),
                     'first_wake_delay_s': w[0]['at'] - events[0][0], 'wakes': w})
    return {'events': len(events), 'span_s': events[-1][0] - events[0][0],
            'gaps_s': [round(b[0] - a[0], 1) for a, b in zip(events, events[1:])], 'runs': rows,
            'stale_send': send_with_version(15, 14), 'fresh_send': send_with_version(14, 14)}


if __name__ == '__main__':
    print(json.dumps(summary(), indent=1))
