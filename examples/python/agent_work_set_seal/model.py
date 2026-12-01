"""When is an agent run complete? Three completion rules over one dynamic work set. Author: Sandeep Belgavi.

A planner admits subtasks in rounds while earlier subtasks run; a finishing subtask may spawn a child.
Rules compared:
  empty_queue     complete as soon as nothing is outstanding
  quiet_period    complete when nothing has been outstanding for quiet_ms
  sealed_barrier  complete when the planner has sealed the work set and nothing is outstanding;
                  planner admissions after the seal are refused, children of running items are allowed
The same model runs in the browser lab (labs/_shared/daily-20261116-model.js); the site test checks both agree.
Integer milliseconds and a seeded mulberry32 generator keep the two implementations identical. No network, no model.
"""
from __future__ import annotations

MODEL_VERSION = '2026-11-16.1'
M32 = 0xFFFFFFFF
RULES = ('empty_queue', 'quiet_period', 'sealed_barrier')
ADMIT_ORDERS = ('before_finish', 'after_finish')
TRACE_LIMIT = 60
LIMITS = ('One planner and one process; admission and completion are atomic steps in a single event order. '
          'Real systems add crashes, lost messages and clocks; a durable counter or a phaser gives the same rule there. '
          'Durations are synthetic draws, not measurements.')


def imul(a, b):
    return ((a & M32) * (b & M32)) & M32


def rng(seed):
    """mulberry32, identical to the JavaScript port."""
    state = [seed & M32]

    def nxt():
        a = (state[0] + 0x6D2B79F5) & M32
        state[0] = a
        t = imul(a ^ (a >> 15), 1 | a)
        t = ((t + imul(t ^ (t >> 7), 61 | t)) & M32) ^ t
        return ((t ^ (t >> 14)) & M32) / 4294967296
    return nxt


BASE = {'rule': 'empty_queue', 'planner_rounds': 4, 'items_per_round': 3, 'planner_think_ms': 1500,
        'item_min_ms': 200, 'item_max_ms': 800, 'child_spawn_pct': 0, 'child_admit': 'before_finish',
        'quiet_ms': 500, 'late_admit': 'no', 'late_after_ms': 2000, 'seed': 16}
PRESETS = {
    'empty_queue_slow_planner': {},
    'empty_queue_fast_planner': {'planner_think_ms': 100},
    'quiet_period_short': {'rule': 'quiet_period'},
    'quiet_period_long': {'rule': 'quiet_period', 'quiet_ms': 2000},
    'sealed_barrier': {'rule': 'sealed_barrier'},
    'sealed_children_before_finish': {'rule': 'sealed_barrier', 'child_spawn_pct': 50},
    'sealed_children_after_finish': {'rule': 'sealed_barrier', 'child_spawn_pct': 50, 'child_admit': 'after_finish'},
    'sealed_late_admission': {'rule': 'sealed_barrier', 'late_admit': 'yes'},
    'empty_queue_late_admission': {'planner_think_ms': 100, 'late_admit': 'yes'},
}


def _int_in(p, k, lo, hi):
    v = p.get(k)
    if not isinstance(v, int) or isinstance(v, bool):
        raise ValueError(k + ' must be a whole number')
    if not lo <= v <= hi:
        raise ValueError(f'{k} must be between {lo} and {hi}')


def validate(p):
    if p.get('rule') not in RULES:
        raise ValueError('rule must be empty_queue, quiet_period or sealed_barrier')
    if p.get('child_admit') not in ADMIT_ORDERS:
        raise ValueError('child_admit must be before_finish or after_finish')
    if p.get('late_admit') not in ('yes', 'no'):
        raise ValueError('late_admit must be yes or no')
    _int_in(p, 'planner_rounds', 1, 12)
    _int_in(p, 'items_per_round', 1, 10)
    _int_in(p, 'planner_think_ms', 0, 5000)
    _int_in(p, 'item_min_ms', 10, 10000)
    _int_in(p, 'item_max_ms', 10, 10000)
    _int_in(p, 'child_spawn_pct', 0, 100)
    _int_in(p, 'quiet_ms', 0, 10000)
    _int_in(p, 'late_after_ms', 0, 20000)
    _int_in(p, 'seed', 0, 1000000)
    if p['item_max_ms'] < p['item_min_ms']:
        raise ValueError('item_max_ms must be at least item_min_ms')


def run(p):
    validate(p)
    r = rng(p['seed'])
    span = p['item_max_ms'] - p['item_min_ms'] + 1
    events = []            # [time, seq, kind, data]
    seq = [0]

    def push(t, kind, data):
        events.append([t, seq[0], kind, data])
        seq[0] += 1

    for i in range(p['planner_rounds']):
        push(i * p['planner_think_ms'], 'round', i)
    if p['late_admit'] == 'yes':
        push((p['planner_rounds'] - 1) * p['planner_think_ms'] + p['late_after_ms'], 'late', None)

    st = {'outstanding': 0, 'admitted': 0, 'sealed': False, 'declared': None, 'children': 0, 'refused': 0}
    items = {}
    order = []
    trace = []

    def note(t, text):
        if len(trace) < TRACE_LIMIT:
            trace.append({'t_ms': t, 'event': text, 'outstanding': st['outstanding']})

    def admit(t, item_id, kind):
        dur = p['item_min_ms'] + int(r() * span)
        st['outstanding'] += 1
        st['admitted'] += 1
        items[item_id] = {'id': item_id, 'kind': kind, 'admitted_ms': t, 'finished_ms': t + dur}
        order.append(item_id)
        push(t + dur, 'finish', item_id)
        note(t, f'admit {item_id} ({kind}, runs {dur} ms)')

    def declare(t):
        st['declared'] = t
        note(t, 'RUN DECLARED COMPLETE')

    def check(t):
        if st['declared'] is not None or st['outstanding'] != 0:
            return
        rule = p['rule']
        if rule == 'empty_queue' and st['admitted'] > 0:
            declare(t)
        elif rule == 'sealed_barrier' and st['sealed']:
            declare(t)
        elif rule == 'quiet_period' and st['admitted'] > 0:
            push(t + p['quiet_ms'], 'quiet_check', st['admitted'])
            note(t, f'queue empty; check again at {t + p["quiet_ms"]} ms')

    while events:
        k = min(range(len(events)), key=lambda j: (events[j][0], events[j][1]))
        t, _, kind, data = events.pop(k)
        if kind == 'round':
            for i in range(p['items_per_round']):
                admit(t, f'R{data + 1}.{i + 1}', 'planner')
            if data == p['planner_rounds'] - 1:
                st['sealed'] = True
                note(t, 'planner seals the work set')
                check(t)
        elif kind == 'late':
            if p['rule'] == 'sealed_barrier':
                st['refused'] += 1
                note(t, 'planner admission after the seal REFUSED')
            else:
                admit(t, 'LATE', 'late planner')
        elif kind == 'quiet_check':
            if st['declared'] is None and st['outstanding'] == 0 and st['admitted'] == data:
                declare(t)
        else:
            it = items[data]
            spawn = p['child_spawn_pct'] > 0 and r() * 100 < p['child_spawn_pct']
            cid = f'{data}c'
            if spawn and p['child_admit'] == 'before_finish':
                st['children'] += 1
                admit(t, cid, 'child')
            st['outstanding'] -= 1
            note(t, f'finish {data}')
            check(t)
            if spawn and p['child_admit'] == 'after_finish':
                st['children'] += 1
                admit(t, cid, 'child')
            it['finished_ms'] = t

    true_done = max((items[i]['finished_ms'] for i in order), default=0)
    dec = st['declared']
    after = [i for i in order if dec is not None and items[i]['finished_ms'] > dec]
    rows = []
    for i in order:
        it = items[i]
        status = ('never declared' if dec is None else
                  'finished after the declaration' if it['finished_ms'] > dec else 'finished before the declaration')
        rows.append({'item': i, 'kind': it['kind'], 'admitted_ms': it['admitted_ms'], 'finished_ms': it['finished_ms'], 'status': status})
    if st['refused']:
        rows.append({'item': 'LATE', 'kind': 'late planner', 'admitted_ms': None, 'finished_ms': None, 'status': 'refused after the seal'})
    if dec is None:
        verdict = 'never declared complete'
    elif dec < true_done:
        verdict = 'premature'
    elif dec == true_done:
        verdict = 'correct, no wait'
    else:
        verdict = f'correct, {dec - true_done} ms after the last item'
    metrics = {'rule': p['rule'], 'verdict': verdict, 'declared_complete_ms': dec, 'true_done_ms': true_done,
               'items_admitted': st['admitted'], 'children_admitted': st['children'],
               'items_after_declaration': len(after), 'refused_after_seal': st['refused'],
               'wait_after_last_item_ms': (dec - true_done) if dec is not None and dec >= true_done else 0}
    return {'model_version': MODEL_VERSION, 'metrics': metrics, 'rows': rows, 'trace': trace, 'limits': LIMITS}


def run_preset(name, **over):
    p = dict(BASE)
    p.update(PRESETS[name])
    p.update(over)
    return run(p)
