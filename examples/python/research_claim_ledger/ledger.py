"""A claim ledger for AI-assisted analyses: who contributed what, which checks are still open, and a rule that a
narrative note cannot close an objection. Author: Sandeep Belgavi.

Original teaching example; synthetic Belgavi's Book Store returns analysis. Standard library only. No model is
called: the entries marked as model contributions are fixed records written for the example.

A claim is 'supported' only when every check attached to it is closed by evidence of an accepted kind and no
objection against it, or against a claim it depends on, is open. Everything else stays a 'candidate' with the
reasons listed. The rules are deterministic, so two people reading the same ledger get the same status.
"""
import json

ACCEPTED_EVIDENCE = ('rerun', 'test', 'independent_derivation', 'reviewer_signoff')
CONTRIBUTOR_KINDS = ('person', 'model', 'reviewer')


class LedgerError(ValueError):
    pass


def new_ledger():
    return {'contributors': {}, 'claims': {}, 'checks': {}, 'objections': {}, 'log': []}


def add_contributor(L, cid, kind, label):
    if kind not in CONTRIBUTOR_KINDS:
        raise LedgerError(f'unknown contributor kind {kind}')
    L['contributors'][cid] = {'kind': kind, 'label': label}


def add_claim(L, cid, text, by, depends_on=(), artifacts=()):
    for c in by:
        if c not in L['contributors']:
            raise LedgerError(f'claim {cid}: unknown contributor {c}')
    for d in depends_on:
        if d not in L['claims']:
            raise LedgerError(f'claim {cid}: depends on unknown claim {d}')
    L['claims'][cid] = {'text': text, 'by': list(by), 'depends_on': list(depends_on), 'artifacts': list(artifacts)}


def add_check(L, kid, claim, what):
    L['checks'][kid] = {'claim': claim, 'what': what, 'closed_by': None}


def close_check(L, kid, evidence_kind, ref, by):
    if evidence_kind not in ACCEPTED_EVIDENCE:
        L['log'].append({'refused': kid, 'reason': f'{evidence_kind} is not accepted evidence'})
        return False
    L['checks'][kid]['closed_by'] = {'kind': evidence_kind, 'ref': ref, 'by': by}
    return True


def object_to(L, oid, claim, by, text):
    L['objections'][oid] = {'claim': claim, 'by': by, 'text': text, 'resolution': None}


def resolve(L, oid, evidence_kind, ref, by):
    """Close an objection. A narrative (an explanation, however convincing) is recorded but never closes it."""
    o = L['objections'][oid]
    if evidence_kind not in ACCEPTED_EVIDENCE:
        o.setdefault('responses', []).append({'kind': evidence_kind, 'ref': ref, 'by': by})
        L['log'].append({'refused': oid, 'reason': f'{evidence_kind} cannot close an objection'})
        return False
    if evidence_kind == 'reviewer_signoff' and L['contributors'].get(by, {}).get('kind') == 'model':
        L['log'].append({'refused': oid, 'reason': 'a model contributor cannot sign off'})
        return False
    o['resolution'] = {'kind': evidence_kind, 'ref': ref, 'by': by}
    return True


def status(L):
    out = {}

    def reasons_for(cid, seen=()):
        r = []
        for kid, k in L['checks'].items():
            if k['claim'] == cid and k['closed_by'] is None:
                r.append(f'open check {kid}: {k["what"]}')
        for oid, o in L['objections'].items():
            if o['claim'] == cid and o['resolution'] is None:
                r.append(f'open objection {oid} by {o["by"]}')
        for d in L['claims'][cid]['depends_on']:
            if d not in seen and reasons_for(d, seen + (cid,)):
                r.append(f'depends on {d}, which is not supported')
        return r

    for cid, c in L['claims'].items():
        r = reasons_for(cid)
        kinds = sorted({L['contributors'][b]['kind'] for b in c['by']})
        out[cid] = {'status': 'supported' if not r else 'candidate', 'contributed_by': kinds, 'reasons': r}
    return out


def returns_analysis():
    """The synthetic ledger: Tanishka asks whether the October returns-window change lowered refund cost."""
    L = new_ledger()
    add_contributor(L, 'tanishka', 'person', 'framed the question and chose the comparison windows')
    add_contributor(L, 'assistant', 'model', 'wrote the query and the seasonal adjustment, drafted the summary')
    add_contributor(L, 'geetha', 'reviewer', 'finance reviewer, outside the analysis')
    add_contributor(L, 'jenya', 'reviewer', 'warehouse lead, outside the analysis')
    add_claim(L, 'C1', 'Returns within the window fell from 412 to 338 between September and October.', ['assistant'],
              artifacts=['returns_by_month.sql@sha256:5f1c'])
    add_claim(L, 'C2', 'After seasonal adjustment the fall is 12 percent, not 18.', ['assistant', 'tanishka'], depends_on=['C1'],
              artifacts=['adjust.py@sha256:a90e'])
    add_claim(L, 'C3', 'Refund cost fell by about 41,000 in October because of the policy change.', ['assistant'], depends_on=['C2'])
    add_check(L, 'K1', 'C1', 'rerun the query on the frozen export')
    add_check(L, 'K2', 'C2', 'derive the seasonal factor independently from 2025 data')
    add_check(L, 'K3', 'C3', 'rule out the October price change as the cause')
    close_check(L, 'K1', 'rerun', 'rerun-2026-11-12.csv matches 412/338', 'tanishka')
    close_check(L, 'K2', 'narrative', 'the assistant explained why the factor is right', 'assistant')   # refused
    close_check(L, 'K2', 'independent_derivation', 'factor 1.07 from 2025 data, Geetha', 'geetha')
    object_to(L, 'O1', 'C3', 'jenya', 'October also had a carrier delay; late parcels returned outside the window')
    resolve(L, 'O1', 'narrative', 'the assistant says the delay affected under 2 percent of orders', 'assistant')  # refused
    object_to(L, 'O2', 'C2', 'geetha', 'the adjustment uses net, not gross, refunds')
    resolve(L, 'O2', 'test', 'test_adjust_uses_gross passes on adjust.py@sha256:a90e', 'tanishka')
    return L


def build():
    L = returns_analysis()
    return {'status': status(L), 'refused': L['log']}


if __name__ == '__main__':
    print(json.dumps(build(), indent=1))
