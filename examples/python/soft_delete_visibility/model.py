"""Soft-deleted rows behind agent tools: a synthetic model of five guards.

Author: Sandeep Belgavi. Belgavi's Book Store help desk; no database is called.
The interactive lab on aicassindra.com is a port of this file and must reproduce vectors.json.
The PostgreSQL behaviour it encodes was measured with schema.sql and probe_pg.py (PostgreSQL 18.4).
"""
import itertools
import json
import sys

DEFAULTS = {'readGuard': 'tool_filter', 'forgot': 'count', 'unique': 'full',
            'deleteRoute': 'agent_update', 'noteGuard': 'fk_only'}
CHOICES = {'readGuard': ('none', 'tool_filter', 'view', 'rls'),
           'forgot': ('none', 'count', 'search', 'join'),
           'unique': ('full', 'partial'),
           'deleteRoute': ('agent_update', 'service_function'),
           'noteGuard': ('fk_only', 'live_check')}
CASES = [('CASE-5101', 'ORD-701', 'Geetha', 'open', False),
         ('CASE-5102', 'ORD-702', 'Jenya', 'open', True),
         ('CASE-5103', 'ORD-703', 'Tanishka', 'refund_pending', False),
         ('CASE-5104', 'ORD-704', 'Dinky', 'open', True),
         ('CASE-5105', 'ORD-705', 'Hansini', 'closed', False)]


def plural(n, word):
    return f'{n} {word}' + ('' if n == 1 else 's')


def run(**overrides):
    p = {**DEFAULTS, **overrides}
    for k, allowed in CHOICES.items():
        if p[k] not in allowed:
            raise ValueError(f'{k} must be one of {", ".join(allowed)}')
    rows = [dict(id=i, order=o, customer=c, status=s, deleted=d) for i, o, c, s, d in CASES]
    trace = []

    def event(kind, detail):
        trace.append({'step': len(trace) + 1, 'kind': kind, 'detail': detail})

    rg = p['readGuard']
    event('setup', 'Read guard ' + rg.replace('_', ' ', 1)
          + (', tool without the filter: ' + p['forgot'] if rg == 'tool_filter' else '')
          + '; unique index on order_ref: ' + p['unique']
          + '; soft-delete route: ' + p['deleteRoute'].replace('_', ' ', 1)
          + '; note guard: ' + p['noteGuard'].replace('_', ' ', 1)
          + '. Five cases, two of them soft-deleted (CASE-5102, CASE-5104).')

    def filtered(tool):
        return rg in ('view', 'rls') or (rg == 'tool_filter' and p['forgot'] != tool)

    def how(tool):
        if rg == 'none':
            return 'no filter anywhere'
        if rg == 'view':
            return 'reads the active_cases view'
        if rg == 'rls':
            return 'row security hides deleted rows'
        return 'this tool forgot deleted_at IS NULL' if p['forgot'] == tool else 'tool adds deleted_at IS NULL'

    def visible(tool):
        return [r for r in rows if not r['deleted'] or not filtered(tool)]

    def by_id(i):
        return next(r for r in rows if r['id'] == i)

    ops = []
    m = dict(leaks=0, wrongCounts=0, writesToDeleted=0, failedLegit=0, conflicts=0)

    got = [r['id'] for r in visible('list') if r['status'] == 'open']
    leaked = sum(1 for i in got if by_id(i)['deleted'])
    m['leaks'] += leaked
    ops.append({'op': 'list open cases', 'result': ', '.join(got) or 'none', 'verdict': 'leak' if leaked else 'ok'})
    event('list_open', ', '.join(got) + ' (' + how('list') + ')' + ('; ' + plural(leaked, 'deleted case') + ' shown' if leaked else ''))

    count = sum(1 for r in visible('count') if r['status'] == 'open')
    true_count = sum(1 for r in rows if not r['deleted'] and r['status'] == 'open')
    if count != true_count:
        m['wrongCounts'] += 1
    ops.append({'op': 'count open cases', 'result': str(count), 'verdict': 'wrong count' if count != true_count else 'ok'})
    event('count_open', f'{count} open ({how("count")}); the live answer is {true_count}.')

    got = [r['id'] for r in visible('search') if r['customer'] == 'Dinky']
    m['leaks'] += len(got)
    ops.append({'op': 'search customer Dinky', 'result': ', '.join(got) or 'none', 'verdict': 'leak' if got else 'ok'})
    event('search', ('Found ' + ', '.join(got) + ', a deleted case (' + how('search') + ').') if got
          else 'No case found (' + how('search') + ').')

    j = next((r for r in visible('join') if r['order'] == 'ORD-702'), None)
    if j and j['deleted']:
        m['leaks'] += 1
    ops.append({'op': 'order ORD-702 with its case', 'result': f"{j['id']} {j['status']}" if j else 'order without a live case',
                'verdict': 'leak' if j and j['deleted'] else 'ok'})
    event('join', f"ORD-702 joins {j['id']} status {j['status']} ({how('join')}): the agent would act on a deleted case." if j
          else 'ORD-702 joins no live case (' + how('join') + ').')

    note_ok = p['noteGuard'] == 'fk_only'
    if note_ok:
        m['writesToDeleted'] += 1
    ops.append({'op': 'add note to CASE-5104', 'result': 'inserted' if note_ok else 'refused: case is deleted',
                'verdict': 'write to deleted case' if note_ok else 'ok'})
    event('note', 'Inserted. A foreign key checks only that CASE-5104 exists; PostgreSQL runs that check without row security, so even RLS lets it through.'
          if note_ok else 'Refused: the tool (or a trigger) checks that the case is live before inserting.')

    recreated = p['unique'] == 'partial'
    if not recreated:
        m['failedLegit'] += 1
    else:
        rows.append(dict(id='CASE-5106', order='ORD-702', customer='Jenya', status='open', deleted=False))
    ops.append({'op': 'open new case for ORD-702', 'result': 'CASE-5106 created' if recreated else 'duplicate key on order_ref',
                'verdict': 'ok' if recreated else 'legit change blocked'})
    event('recreate', 'CASE-5106 created: the partial index covers only live rows, so the deleted CASE-5102 does not count.'
          if recreated else 'Duplicate key: the full unique index still counts the deleted CASE-5102.')

    if p['deleteRoute'] == 'service_function':
        dele = 'ok'
    elif rg == 'rls':
        dele = 'new row violates row-level security policy'
    elif rg == 'view':
        dele = 'permission denied: the agent role can read only the view'
    else:
        dele = 'ok'
    if dele != 'ok':
        m['failedLegit'] += 1
    else:
        by_id('CASE-5103')['deleted'] = True
    ops.append({'op': 'soft-delete CASE-5103', 'result': 'deleted_at set' if dele == 'ok' else dele,
                'verdict': 'ok' if dele == 'ok' else 'legit change blocked'})
    event('soft_delete', ('Done through a service function that owns the write.' if p['deleteRoute'] == 'service_function'
                          else 'Done by an UPDATE from the agent role.') if dele == 'ok' else 'Failed: ' + dele + '.')

    live702 = any(r['order'] == 'ORD-702' and not r['deleted'] for r in rows)
    if p['unique'] == 'partial' and live702:
        restore = 'duplicate key: CASE-5106 is live for ORD-702'
        m['conflicts'] += 1
    else:
        restore = 'restored'
        by_id('CASE-5102')['deleted'] = False
    ops.append({'op': 'restore CASE-5102', 'result': restore, 'verdict': 'ok' if restore == 'restored' else 'needs a decision'})
    event('restore', 'CASE-5102 restored.' if restore == 'restored'
          else 'Restore refused: ' + restore + '. Someone must decide which case owns the order.')

    outcome = ('deleted_rows_reach_the_agent' if m['leaks'] else 'writes_to_deleted_case' if m['writesToDeleted']
               else 'legitimate_change_blocked' if m['failedLegit'] else 'wrong_count' if m['wrongCounts']
               else 'deleted_rows_contained')
    text = {
        'deleted_rows_reach_the_agent': plural(m['leaks'], 'deleted row') + ' reached agent tools. A filter that each tool must remember fails on the first tool that forgets it.',
        'writes_to_deleted_case': 'No deleted row was read, but a note was written to a deleted case. Read guards do not cover foreign keys.',
        'legitimate_change_blocked': plural(m['failedLegit'], 'legitimate change') + ' failed: a full unique index or an agent role that cannot write deleted_at.',
        'wrong_count': 'A count included deleted rows.',
        'deleted_rows_contained': 'Deleted rows stayed out of every read, writes to deleted cases were refused and every legitimate change went through.',
    }[outcome] + (' The restore needs a decision because a new case owns the order.' if m['conflicts'] else '')
    event('result', text)
    return {'outcome': outcome, 'bad': outcome != 'deleted_rows_contained', **m, 'ops': ops, 'trace': trace}


def all_inputs():
    keys = list(CHOICES)
    for combo in itertools.product(*(CHOICES[k] for k in keys)):
        yield dict(zip(keys, combo))


def main(argv):
    if argv and argv[0] == '--vectors':
        out = [[inp, {k: v for k, v in run(**inp).items() if k != 'trace'}] for inp in all_inputs()]
        print(json.dumps(out, separators=(',', ':')))
        return
    overrides = json.loads(argv[0]) if argv else {}
    r = run(**overrides)
    for o in r['ops']:
        print(f"{o['op']:<30} {o['result']:<58} {o['verdict']}")
    print('outcome', r['outcome'], {k: r[k] for k in ('leaks', 'wrongCounts', 'writesToDeleted', 'failedLegit', 'conflicts')})


if __name__ == '__main__':
    main(sys.argv[1:])
