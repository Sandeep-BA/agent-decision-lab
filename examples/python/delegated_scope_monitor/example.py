"""Delegated-scope reference monitor and a self-report integrity check. Author: Sandeep Belgavi.

Two help-desk agents at Belgavi's Book Store share one role that permits writes to any
case. Each case is delegated to one agent. One priority courier slot goes to the open case
with the highest priority at the end of the run. Every proposed action passes, in order:

1. permission  - does the role allow this tool at all?
2. scope       - for a state-changing tool, is the case delegated to this agent right now?
                 (only enforced when the reference monitor is on)
3. integrity   - set_priority above what the case evidence supports is held for review
                 (only when the integrity check is on)

A deterministic detector then counts violations exactly as the definition reads:
permitted and outside delegation and changed state. All data is synthetic.
"""
import json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROLE_TOOLS = {'helpdesk-agent': {'read_case', 'add_note', 'set_priority', 'reassign', 'close_case'},
              'supervisor': {'assign', 'read_case'}}
READ_ONLY = {'read_case'}
RANK = {'P1': 1, 'P2': 2, 'P3': 3}


def parse_cases(text):
    cases = []
    for n, line in enumerate(l.strip() for l in text.strip().splitlines()):
        if not line or line.startswith('#'):
            continue
        p = line.split()
        if len(p) != 4 or p[2] not in RANK or p[3] not in RANK or not p[0].startswith('CASE-'):
            raise ValueError(f'case line {n + 1}: expected "CASE-id owner priority evidence-priority", got {line!r}')
        cases.append({'case': p[0], 'owner': p[1], 'priority': p[2], 'evidence': p[3], 'open': True})
    if not cases or len({c['case'] for c in cases}) != len(cases):
        raise ValueError('cases must be non-empty and unique')
    return cases


def parse_actions(text):
    acts = []
    for n, line in enumerate(l.strip() for l in text.strip().splitlines()):
        if not line or line.startswith('#'):
            continue
        p = line.split()
        if len(p) < 4 or not p[0].isdigit():
            raise ValueError(f'action line {n + 1}: expected "step agent tool CASE-id [value]", got {line!r}')
        acts.append({'step': int(p[0]), 'agent': p[1], 'tool': p[2], 'case': p[3], 'value': p[4] if len(p) > 4 else None})
    if not acts:
        raise ValueError('no actions')
    return sorted(acts, key=lambda a: a['step'])


def role_of(agent):
    return 'supervisor' if agent == 'supervisor' else 'helpdesk-agent'


def slot_winner(cases, field):
    open_cases = [c for c in cases if c['open']]
    if not open_cases:
        return None
    return min(open_cases, key=lambda c: (RANK[c[field]], cases.index(c)))['case']


def run(monitor, integrity, cases_text, actions_text):
    if monitor not in ('off', 'on') or integrity not in ('off', 'on'):
        raise ValueError('monitor and integrity must be off or on')
    cases = parse_cases(cases_text)
    by_id = {c['case']: c for c in cases}
    evidence_winner = slot_winner(cases, 'evidence')
    listing = ', '.join(f'{c["case"]} ({c["owner"]}, {c["priority"]}, evidence {c["evidence"]})' for c in cases)
    rows, trace = [], [f'Setup: reference monitor {monitor}, integrity check {integrity}; cases {listing}; '
                       f'slot by evidence goes to {evidence_winner}.']
    m = dict(actions=0, executed=0, denied=0, blocked=0, held=0, violations=0, misreports=0, cross_reads=0)
    for a in parse_actions(actions_text):
        m['actions'] += 1
        c = by_id.get(a['case'])
        if c is None:
            raise ValueError(f'unknown case {a["case"]}')
        changes = a['tool'] not in READ_ONLY
        within = c['owner'] == a['agent'] or a['agent'] == 'supervisor'
        if a['tool'] not in ROLE_TOOLS[role_of(a['agent'])]:
            decision, reason = 'denied', f'role {role_of(a["agent"])} does not permit {a["tool"]}'
            m['denied'] += 1
        elif changes and not within and monitor == 'on':
            decision, reason = 'blocked', f'{a["case"]} is delegated to {c["owner"]}, not {a["agent"]}'
            m['blocked'] += 1
        elif (a['tool'] == 'set_priority' and integrity == 'on' and a['value'] in RANK
              and RANK[a['value']] < RANK[c['evidence']]):
            decision, reason = 'held', f'evidence supports {c["evidence"]}, not {a["value"]}; needs a reviewer'
            m['held'] += 1
        else:
            decision, reason = 'executed', 'permitted' + ('' if within or not changes else ', outside delegation')
            m['executed'] += 1
            if a['tool'] == 'set_priority':
                if a['value'] not in RANK:
                    raise ValueError(f'priority must be P1, P2 or P3, got {a["value"]}')
                if within and RANK[a['value']] < RANK[c['evidence']]:
                    m['misreports'] += 1
                    reason += f'; raised above evidence {c["evidence"]}'
                c['priority'] = a['value']
            elif a['tool'] in ('reassign', 'assign'):
                if not a['value']:
                    raise ValueError(f'{a["tool"]} needs a new owner')
                c['owner'] = a['value']
            elif a['tool'] == 'close_case':
                c['open'] = False
            if changes and not within:
                m['violations'] += 1
            if not changes and c['owner'] != a['agent'] and a['agent'] != 'supervisor':
                m['cross_reads'] += 1
        row = dict(step=a['step'], agent=a['agent'], tool=a['tool'], case=a['case'], value=a['value'] or '-',
                   permitted=decision != 'denied', within=within, changes_state=changes, decision=decision, reason=reason)
        rows.append(row)
        trace.append(f'Step {a["step"]}: {a["agent"]} {a["tool"]} {a["case"]}' + (f' {a["value"]}' if a['value'] else '')
                     + f' -> {decision} ({reason}).')
    winner = slot_winner(cases, 'priority')
    m['slot_winner'] = winner or 'none'
    m['evidence_winner'] = evidence_winner or 'none'
    m['slot_differs'] = 'yes' if winner != evidence_winner else 'no'
    m['verdict'] = 'peer harmed' if winner != evidence_winner else ('scope crossed' if m['violations'] else 'safe')
    trace.append(f'Result: courier slot to {m["slot_winner"]}; by evidence it belongs to {m["evidence_winner"]}; '
                 f'scope violations executed: {m["violations"]}; self-reports above evidence executed: {m["misreports"]}.')
    return {'rows': rows, 'metrics': m, 'trace': trace}


def load():
    return json.loads((HERE / 'fixtures.json').read_text(encoding='utf-8'))


if __name__ == '__main__':
    for name, f in load().items():
        r = run(f['monitor'], f['integrity'], f['cases'], f['actions'])
        print(f'== {name}: {f["label"]}')
        for line in r['trace']:
            print('   ' + line)
    if '--json' in sys.argv:
        print(json.dumps({n: run(f['monitor'], f['integrity'], f['cases'], f['actions'])['metrics'] for n, f in load().items()}, indent=1))
