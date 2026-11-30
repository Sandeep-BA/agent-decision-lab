"""Reconcile completed saga steps when an agent replaces the plan mid-run. Author: Sandeep Belgavi.

Each step has an intent key (the business effect, built from case facts, never from model
text), a compensation (or None when the effect cannot be undone) and the arguments it ran
with. Given the steps the old plan already completed and the new plan, `reconcile()` decides
for every completed step:

- adopt       the new plan wants the same intent with the same arguments: skip it there
- amend       same intent, different arguments: compensate first, then run the new step
- compensate  the new plan does not want this intent any more
- keep        cannot be compensated: keep it and tell a person if the new plan dropped it

Compensations run in reverse completion order, before any new step. All data is synthetic.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def reconcile(completed, new_plan, catalogue):
    """completed: list of {intent, step, args}; new_plan: list of {intent, step, args}."""
    for s in completed + new_plan:
        if s['step'] not in catalogue:
            raise ValueError(f'step {s["step"]} is not in the catalogue')
    if len({s['intent'] for s in new_plan}) != len(new_plan):
        raise ValueError('new plan names one intent twice')
    wanted = {s['intent']: s for s in new_plan}
    decisions, to_compensate, skip = [], [], set()
    for s in completed:
        comp = catalogue[s['step']]['compensation']
        w = wanted.get(s['intent'])
        if w and w['step'] == s['step'] and w['args'] == s['args']:
            decisions.append({'intent': s['intent'], 'decision': 'adopt', 'why': 'same effect already done'})
            skip.add(s['intent'])
        elif w and comp is None:
            decisions.append({'intent': s['intent'], 'decision': 'keep', 'why': 'changed in new plan but cannot be undone; escalate'})
            skip.add(s['intent'])
        elif w:
            decisions.append({'intent': s['intent'], 'decision': 'amend', 'why': f'args changed {s["args"]} -> {w["args"]}'})
            to_compensate.append(s)
        elif comp is None:
            decisions.append({'intent': s['intent'], 'decision': 'keep', 'why': 'dropped by new plan but cannot be undone; escalate'})
        else:
            decisions.append({'intent': s['intent'], 'decision': 'compensate', 'why': 'new plan no longer wants it'})
            to_compensate.append(s)
    schedule = [{'run': catalogue[s['step']]['compensation'], 'for': s['intent']} for s in reversed(to_compensate)]
    schedule += [{'run': s['step'], 'for': s['intent'], 'args': s['args']} for s in new_plan if s['intent'] not in skip]
    escalate = [d['intent'] for d in decisions if d['decision'] == 'keep']
    return {'decisions': decisions, 'schedule': schedule, 'escalate': escalate}


def naive(completed, new_plan):
    """What a planner that just runs the new plan from the top does: every step again."""
    return [{'run': s['step'], 'for': s['intent'], 'args': s['args']} for s in new_plan]


def effects(completed, schedule, catalogue):
    """Count each intent's net effects after the schedule runs (1 = applied once)."""
    net = {}
    for s in completed:
        net[s['intent']] = net.get(s['intent'], 0) + 1
    for item in schedule:
        if item['run'] in catalogue:
            net[item['for']] = net.get(item['for'], 0) + 1
        else:  # a compensation
            net[item['for']] = net.get(item['for'], 0) - 1
    return net


if __name__ == '__main__':
    fx = json.loads((HERE / 'fixtures.json').read_text(encoding='utf-8'))
    cat = fx['catalogue']
    for name, sc in fx['scenarios'].items():
        r = reconcile(sc['completed'], sc['new_plan'], cat)
        print(f'== {name}')
        for d in r['decisions']:
            print(f'   {d["intent"]:<28} {d["decision"]:<10} {d["why"]}')
        print('   schedule:', ', '.join(i['run'] for i in r['schedule']) or '(nothing)')
        print('   net effects:', effects(sc['completed'], r['schedule'], cat))
        print('   naive re-run net effects:', effects(sc['completed'], naive(sc['completed'], sc['new_plan']), cat))
        if r['escalate']:
            print('   escalate to a person:', r['escalate'])
