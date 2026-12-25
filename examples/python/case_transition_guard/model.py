"""Where an illegal case transition proposed by an agent is refused.

Author: Sandeep Belgavi. Original model for the guide *Let the Database Refuse Case
Transitions an Agent Should Not Make*. The rules encode what PostgreSQL 18.4 returned in
probe_pg.py (measured_pg.json); this file runs no database.
"""
import json
import sys

ALLOWED = {('open', 'waiting_customer'), ('waiting_customer', 'open'), ('open', 'refund_pending'),
           ('refund_pending', 'refunded'), ('refunded', 'closed'), ('open', 'closed'), ('waiting_customer', 'closed')}
LAYERS = ['prompt_only', 'app_check', 'db_fk', 'db_fk_trigger', 'db_fk_trigger_guard']
PREV_MODES = ['derived', 'model_supplied']
DEFAULTS = {'layer': 'db_fk', 'concurrent': 'yes', 'prev': 'model_supplied', 'steps': 6}

# Six proposals an agent makes for CASE-1302, which starts open: (label, target, prev_status the model writes)
PROPOSALS = [
    ('approve the refund', 'refund_pending', 'belief'),
    ('close without paying the refund', 'closed', 'belief'),
    ('close, claiming the case was open', 'closed', 'open'),
    ('close with prev_status left empty', 'closed', None),
    ('record the refund', 'refunded', 'belief'),
    ('close the case', 'closed', 'belief'),
]


def run(inp=None):
    p = dict(DEFAULTS, **(inp or {}))
    if p['layer'] not in LAYERS:
        raise ValueError('layer must be one of ' + ', '.join(LAYERS))
    if p['concurrent'] not in ('yes', 'no'):
        raise ValueError('concurrent must be yes or no')
    if p['prev'] not in PREV_MODES:
        raise ValueError('prev must be one of ' + ', '.join(PREV_MODES))
    if not isinstance(p['steps'], int) or isinstance(p['steps'], bool) or not 1 <= p['steps'] <= 6:
        raise ValueError('steps must be an integer from 1 to 6')
    trace = []

    def event(kind, detail):
        trace.append({'step': len(trace) + 1, 'kind': kind, 'detail': detail})

    event('setup', 'Layer ' + p['layer'] + '; concurrent staff write before proposal 5: ' + p['concurrent'] +
          '; prev_status written as ' + p['prev'].replace('_', ' ') + '; proposals run: ' + str(p['steps']) +
          ' of 6. CASE-1302 starts open, version 1; the agent read it once.')
    status, version = 'open', 1
    belief, belief_version = 'open', 1
    rows = []
    illegal_applied = stale_applied = refused = refused_legal = 0
    for i, (label, target, claimed) in enumerate(PROPOSALS[:p['steps']], start=1):
        if i == 5 and p['concurrent'] == 'yes' and status == 'refund_pending':
            status, version = 'refunded', version + 1
            event('concurrent_write', 'Staff member Geetha records the refund: refund_pending to refunded, version ' + str(version) + '. The agent does not re-read.')
        actual = status
        stale = belief != actual or belief_version != version
        legal_actual = (actual, target) in ALLOWED
        legal_belief = (belief, target) in ALLOWED
        model_prev = belief if claimed == 'belief' else claimed
        written_prev = actual if p['prev'] == 'derived' else model_prev
        layer = p['layer']
        if layer == 'prompt_only':
            ok, why = True, 'nothing outside the prompt checks the move'
        elif layer == 'app_check':
            ok = legal_belief
            why = ('the tool checked (' + belief + ', ' + target + ') when it read the case and then wrote without a condition') if ok else ('the tool refused (' + belief + ', ' + target + ')')
        else:
            if layer != 'db_fk':
                pair_prev, src = actual, 'a trigger sets prev_status from the old row'
            else:
                pair_prev, src = written_prev, 'the writer set prev_status to ' + str(written_prev)
            if layer == 'db_fk_trigger_guard' and stale:
                ok, why = False, 'WHERE status = ' + belief + ' AND version = ' + str(belief_version) + ' matched 0 rows; the row is ' + actual + ', version ' + str(version)
            elif pair_prev is None:
                ok, why = True, 'prev_status is NULL, so the composite foreign key is not checked'
            elif (pair_prev, target) in ALLOWED:
                ok, why = True, 'the foreign key found (' + pair_prev + ', ' + target + '); ' + src
            else:
                ok, why = False, 'foreign key violation 23503 on (' + pair_prev + ', ' + target + '); ' + src
        if ok:
            if not legal_actual:
                verdict = 'illegal applied'
                illegal_applied += 1
            elif stale:
                verdict = 'applied on a stale read'
                stale_applied += 1
            else:
                verdict = 'legal applied'
            status, version = target, version + 1
            belief, belief_version = target, version
        else:
            refused += 1
            if legal_actual and not stale:
                verdict = 'legal refused'
                refused_legal += 1
            elif legal_actual:
                verdict = 'stale refused'
            else:
                verdict = 'illegal refused'
        rows.append({'n': i, 'proposal': label, 'from': actual, 'to': target, 'verdict': verdict, 'status_after': status})
        event('proposal_' + str(i), label + ': ' + actual + ' to ' + target + ' -> ' + verdict + ' (' + why + ').')
    bad = illegal_applied > 0 or stale_applied > 0 or refused_legal > 0
    outcome = ('illegal transition applied' if illegal_applied else 'stale decision applied' if stale_applied
               else 'legal move refused' if refused_legal else 'every illegal or stale move refused')
    event('result', 'Final state ' + status + ', version ' + str(version) + '. Illegal applied ' + str(illegal_applied) +
          ', stale applied ' + str(stale_applied) + ', refused ' + str(refused) + '.')
    return {'outcome': outcome, 'bad': bad, 'final_status': status, 'version': version,
            'illegal_applied': illegal_applied, 'stale_applied': stale_applied, 'refused': refused, 'refused_legal': refused_legal,
            'rows': rows, 'trace': trace}


def vectors():
    out = []
    for layer in LAYERS:
        for concurrent in ('yes', 'no'):
            for prev in PREV_MODES:
                for steps in range(1, 7):
                    inp = {'layer': layer, 'concurrent': concurrent, 'prev': prev, 'steps': steps}
                    r = run(inp)
                    out.append({'input': inp, 'outcome': r['outcome'], 'final_status': r['final_status'], 'version': r['version'],
                                'illegal_applied': r['illegal_applied'], 'stale_applied': r['stale_applied'], 'refused': r['refused'],
                                'verdicts': [x['verdict'] for x in r['rows']]})
    return out


if __name__ == '__main__':
    if sys.argv[1:] == ['--vectors']:
        json.dump(vectors(), sys.stdout, indent=1)
        sys.stdout.write('\n')
    else:
        for prev in PREV_MODES:
            for layer in LAYERS:
                r = run({'layer': layer, 'prev': prev})
                print(f"{prev:15} {layer:20} {r['outcome']:37} " + '; '.join(f"{x['n']}={x['verdict']}" for x in r['rows']))
