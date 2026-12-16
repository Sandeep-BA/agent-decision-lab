"""Arithmetic model of an agent plan run as bounded fan-out on a durable workflow engine.

Author: Sandeep Belgavi. Python twin of the lab model (daily-20261216-model.js, fanout). No engine runs.
Per unit of work (activity or child) the parent records 3 events; per workflow task 3 more; plus 2 for start and
completion, as measured with fanout_probe.py on the Temporal dev server. Workflow tasks are a lower bound:
1 + waves for activities, 1 + 2 * waves for children. Limits are Temporal's documented defaults.
Usage: python fanout_model.py [--json]
"""
import json
import math
import sys

LIMIT, WARN, PENDING = 51200, 10240, 2000
SHAPES = ('activities', 'child_per_item', 'batched')
POLICIES = ('TERMINATE', 'REQUEST_CANCEL', 'ABANDON')


def fanout(shape, items, batch, window, inner, item_seconds, policy='REQUEST_CANCEL', cancel_at=0):
    if shape not in SHAPES or policy not in POLICIES or min(items, batch, window, inner, item_seconds) < 1 or cancel_at < 0:
        raise ValueError('invalid input')
    batched, children = shape == 'batched', shape != 'activities'
    size = min(batch, items) if batched else 1
    units = math.ceil(items / size)
    pending = min(window, units)
    waves = math.ceil(units / window)
    wft = 1 + (2 if children else 1) * waves
    parent = 2 + 3 * units + 3 * wft
    child, child_seconds = 0, item_seconds
    if batched:
        cw = math.ceil(size / inner)
        child, child_seconds = 2 + 3 * size + 3 * (1 + cw), cw * item_seconds
    elif children:
        child = 2 + 3 + 3 * 2
    worst = max(parent, child)
    hist = 'over' if worst > LIMIT else 'warn' if worst > WARN else 'ok'
    unit_seconds = child_seconds if batched else item_seconds
    makespan = waves * unit_seconds
    done, half, cancelled, orphan, running = items, 0, 0, 0, 0
    if cancel_at and cancel_at < makespan:
        k = cancel_at // unit_seconds
        done_units = min(units, k * window)
        running = min(window, units - done_units)
        done_items = min(items, done_units * size)
        in_run, in_flight = 0, running
        if batched:
            inner_done = min(size, ((cancel_at - k * unit_seconds) // item_seconds) * inner)
            in_run = inner_done * running
            in_flight = running * min(inner, size - inner_done)
        not_started = items - done_items - in_run - in_flight
        if not children:
            done, half, cancelled = done_items, in_flight, max(0, not_started)
        elif policy == 'TERMINATE':
            done, half, cancelled = done_items + in_run, in_flight, max(0, not_started)
        elif policy == 'REQUEST_CANCEL':
            done, cancelled = done_items + in_run + in_flight, max(0, not_started)
        else:
            orphan = max(0, min(items - done_items, running * size if batched else running))
            done = done_items + orphan
            cancelled = max(0, items - done)
    if pending > PENDING:
        outcome = 'pending_limit_exceeded'
    elif hist == 'over':
        outcome = 'history_limit_exceeded'
    elif half > 0:
        outcome = 'half_done_items'
    elif hist == 'warn':
        outcome = 'history_warning'
    else:
        outcome = 'within_limits'
    return {'outcome': outcome, 'units': units, 'waves': waves, 'parentEvents': parent, 'workflowTasks': wft,
            'childEvents': child, 'pendingPeak': pending, 'makespanSeconds': makespan, 'itemsDone': done,
            'halfDone': half, 'cancelledItems': cancelled, 'orphanItems': orphan, 'runningAtStop': running}


DEFAULT = dict(shape='batched', items=3000, batch=100, window=20, inner=10, item_seconds=2, policy='REQUEST_CANCEL', cancel_at=0)
SCENARIOS = {
    'default': {}, 'activities': {'shape': 'activities'}, 'child_per_item': {'shape': 'child_per_item'},
    'activities_20000': {'shape': 'activities', 'items': 20000}, 'wide_window': {'shape': 'child_per_item', 'window': 3000},
    'stop_terminate': {'cancel_at': 30, 'policy': 'TERMINATE'}, 'stop_cancel': {'cancel_at': 30},
    'stop_abandon': {'cancel_at': 30, 'policy': 'ABANDON'}, 'probe_shape': {'items': 40, 'window': 8, 'batch': 10, 'inner': 1},
}

if __name__ == '__main__':
    rows = {k: fanout(**{**DEFAULT, **v}) for k, v in SCENARIOS.items()}
    if '--json' in sys.argv:
        print(json.dumps(rows, indent=1))
    else:
        for k, r in rows.items():
            print(f"{k:18} {r['outcome']:24} parent~{r['parentEvents']:>6} child~{r['childEvents']:>4} done {r['itemsDone']:>5} mid-way {r['halfDone']:>3} no-reader {r['orphanItems']:>4}")
