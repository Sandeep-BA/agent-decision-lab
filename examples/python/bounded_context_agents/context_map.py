"""A context map as data, and a checker for every message that crosses a boundary.

Author: Sandeep Belgavi. Synthetic help desk for a fictional book store. Standard library only.
Usage: python context_map.py   (replays synthetic_messages.json and prints what each boundary accepted or rejected)
"""
import json
import sys
from pathlib import Path

CONTEXTS = {
    'customer_care': {'owns': ['case', 'conversation'], 'agent': True},
    'returns': {'owns': ['return_request', 'condition', 'return_window'], 'agent': True},
    'fulfilment': {'owns': ['parcel', 'shipment', 'stock'], 'agent': False},
    'billing': {'owns': ['invoice', 'refund', 'tax'], 'agent': False},
}

# Published language: message type -> schema (field -> type, required). Each arrow names who may send what to whom.
SCHEMAS = {
    'ReturnAuthorized': {'case_id': str, 'order_id': str, 'lines': list, 'authorized_amount': (int, float)},
    'ParcelReceived': {'parcel_id': str, 'order_id': str, 'condition_code': str},
    'RefundIssued': {'case_id': str, 'invoice_id': str, 'refund_amount': (int, float)},
    'CaseUpdate': {'case_id': str, 'summary': str},
}
ARROWS = [
    ('returns', 'billing', 'ReturnAuthorized', 'customer-supplier'),
    ('fulfilment', 'returns', 'ParcelReceived', 'published language'),
    ('billing', 'customer_care', 'RefundIssued', 'published language'),
    ('returns', 'customer_care', 'CaseUpdate', 'open host'),
]
CONDITION_CODES = {'unopened', 'opened', 'damaged_in_transit', 'damaged_by_reader'}
# Terms that belong to another context: a field name using them in the wrong message is a translation that never happened.
FOREIGN_TERMS = {'ReturnAuthorized': ['parcel', 'invoice', 'tax'], 'ParcelReceived': ['refund', 'invoice'],
                 'RefundIssued': ['parcel', 'condition'], 'CaseUpdate': ['refund_amount', 'invoice']}


def check(message):
    """Return a list of reasons the message may not cross; empty means it may."""
    src, dst, kind, body = message.get('from'), message.get('to'), message.get('type'), message.get('body')
    arrow = next((a for a in ARROWS if a[:3] == (src, dst, kind)), None)
    if arrow is None:
        return [f'no arrow {src} -> {dst} for {kind}']
    if not isinstance(body, dict):
        return ['body is not a structured message']
    schema, reasons = SCHEMAS[kind], []
    for field, typ in schema.items():
        if field not in body:
            reasons.append(f'missing {field}')
        elif not isinstance(body[field], typ) or isinstance(body[field], bool):
            reasons.append(f'{field} has the wrong type')
    for field in sorted(set(body) - set(schema)):
        term = next((t for t in FOREIGN_TERMS[kind] if t in field), None)
        reasons.append(f'unknown field {field}' + (f' (a {term} term from another context)' if term else ''))
    if kind == 'ParcelReceived' and body.get('condition_code') not in CONDITION_CODES:
        reasons.append('condition_code is not in the published list')
    if kind == 'ReturnAuthorized' and isinstance(body.get('authorized_amount'), (int, float)) and body['authorized_amount'] <= 0:
        reasons.append('authorized_amount must be positive')
    return reasons


def replay(messages):
    rows = []
    for m in messages:
        reasons = check(m)
        rows.append({'id': m['id'], 'from': m.get('from'), 'to': m.get('to'), 'type': m.get('type'), 'accepted': not reasons, 'reasons': reasons})
    return rows


if __name__ == '__main__':
    msgs = json.loads((Path(__file__).parent / 'synthetic_messages.json').read_text(encoding='utf-8'))
    rows = replay(msgs)
    if '--json' in sys.argv:
        print(json.dumps(rows, indent=1))
    else:
        for r in rows:
            print(f"{r['id']:4} {r['from'] or '-':13} -> {r['to'] or '-':13} {r['type'] or '-':16} {'accepted' if r['accepted'] else 'REJECTED: ' + '; '.join(r['reasons'])}")
        print(f"{sum(not r['accepted'] for r in rows)} of {len(rows)} messages rejected at a boundary")
