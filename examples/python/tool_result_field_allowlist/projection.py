"""Project agent tool results through a reviewed, versioned field allowlist, detect upstream additions,
and replay recorded decisions before exposing a new field.

Author: Sandeep Belgavi. Original teaching example; synthetic Belgavi's Book Store order records.
`decide` stands in for the model: it is a deterministic stub that, like a model, uses whatever fields it is
shown. In a real replay you call the model with the recorded inputs and the candidate projection.
"""
import json

# Version 3 of the allowlist for the order lookup tool, reviewed and recorded with each decision.
ALLOWLIST = {
    'version': 3,
    'fields': {
        'order_id': 'string',
        'status': 'string',
        'delivered_days_ago': 'integer',
        'amount': 'number',
        'items': 'array',
    },
}


def flatten_keys(obj, prefix=''):
    keys = set()
    if isinstance(obj, dict):
        for k, v in obj.items():
            path = prefix + k
            keys.add(path)
            if isinstance(v, dict):
                keys |= flatten_keys(v, path + '.')
    return keys


def project(record, allowlist=ALLOWLIST):
    """Return only allowlisted fields plus the allowlist version, and report what was dropped."""
    shown = {k: record[k] for k in allowlist['fields'] if k in record}
    dropped = sorted(flatten_keys(record) - set(allowlist['fields']))
    missing = sorted(k for k in allowlist['fields'] if k not in record)
    return {'projection_version': allowlist['version'], 'result': shown}, {'dropped': dropped, 'missing': missing}


def upstream_additions(samples, allowlist=ALLOWLIST, known_dropped=()):
    """Fields seen upstream that are neither allowlisted nor already reviewed and rejected."""
    seen = set()
    for s in samples:
        seen |= flatten_keys(s)
    return sorted(seen - set(allowlist['fields']) - set(known_dropped))


def decide(view):
    """Deterministic stand-in for the agent's refund decision. It reacts to any field it can see."""
    r = view['result']
    if r.get('status') != 'delivered':
        return 'refuse'
    if r.get('delivered_days_ago', 99) > 30:
        return 'refuse'
    risk = r.get('risk_score')
    if risk is not None and risk >= 0.7:
        return 'escalate'
    if r.get('loyalty_tier') == 'gold':
        return 'approve'
    return 'approve' if r.get('amount', 0) <= 2000 else 'escalate'


def replay(records, current, candidate):
    """Decisions under the current and the candidate projection for the same recorded inputs."""
    changes = []
    for rec in records:
        a = decide(project(rec, current)[0])
        b = decide(project(rec, candidate)[0])
        if a != b:
            changes.append({'order_id': rec['order_id'], 'before': a, 'after': b})
    return {'cases': len(records), 'changed': len(changes), 'changes': changes}


def with_field(allowlist, name, kind):
    fields = dict(allowlist['fields'])
    fields[name] = kind
    return {'version': allowlist['version'] + 1, 'fields': fields}


def records():
    """Twelve synthetic order lookups as the upstream service returns them after its last release."""
    base = [
        ('BB-9001', 'delivered', 4, 640.0, 0.12, 'standard'), ('BB-9002', 'delivered', 12, 1250.0, 0.81, 'gold'),
        ('BB-9003', 'shipped', 0, 300.0, 0.05, 'standard'), ('BB-9004', 'delivered', 35, 220.0, 0.10, 'gold'),
        ('BB-9005', 'delivered', 2, 2400.0, 0.20, 'gold'), ('BB-9006', 'delivered', 9, 180.0, 0.74, 'standard'),
        ('BB-9007', 'delivered', 21, 990.0, 0.33, 'standard'), ('BB-9008', 'cancelled', 0, 410.0, 0.02, 'standard'),
        ('BB-9009', 'delivered', 1, 3100.0, 0.91, 'standard'), ('BB-9010', 'delivered', 28, 75.0, 0.68, 'gold'),
        ('BB-9011', 'delivered', 6, 1999.0, 0.70, 'standard'), ('BB-9012', 'delivered', 14, 2600.0, 0.15, 'standard'),
    ]
    out = []
    for oid, status, days, amount, risk, tier in base:
        out.append({'order_id': oid, 'status': status, 'delivered_days_ago': days, 'amount': amount,
                    'items': [{'isbn': '9780306406157', 'qty': 1}], 'risk_score': risk, 'loyalty_tier': tier,
                    'internal': {'warehouse_note': 'synthetic'}})
    return out


def build():
    recs = records()
    view, report = project(recs[1])
    additions = upstream_additions(recs)
    risk = replay(recs, ALLOWLIST, with_field(ALLOWLIST, 'risk_score', 'number'))
    tier = replay(recs, ALLOWLIST, with_field(ALLOWLIST, 'loyalty_tier', 'string'))
    return {'example_projection': view, 'example_report': report, 'upstream_additions': additions,
            'replay_add_risk_score': risk, 'replay_add_loyalty_tier': tier}


if __name__ == '__main__':
    print(json.dumps(build(), indent=1))
