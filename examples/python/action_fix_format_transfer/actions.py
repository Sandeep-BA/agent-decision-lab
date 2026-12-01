"""Reject agent actions that are not in the offered set, in two interface formats, and report an intervention's
repair and damage separately. Author: Sandeep Belgavi.

The two formats follow the shape described in arXiv 2611.18514 (Aghzal, Geva, Stein, Yao; 13 November 2026):
a JSON action list with a JSON reply, and a numbered Markdown list with a two-line [THOUGHT]/[ACTION] reply.
The evaluation counts below are synthetic; they are not the paper's data.
"""
from __future__ import annotations

import json
import re

OFFERED = [
    {'type': 'CLICK', 'text': 'Returns and refunds', 'selector': '//nav/a[3]'},
    {'type': 'CLICK', 'text': 'Order history', 'selector': '//nav/a[2]'},
    {'type': 'TYPE', 'text': 'Order number', 'selector': '//form/input[1]'},
]


def render(offered, fmt):
    if fmt == 'json':
        return json.dumps([{'action': a['type'], 'text': a['text'], 'selector': a['selector']} for a in offered])
    return '\n'.join(f'{i}. [{a["type"]}] "{a["text"]}"\n   selector: {a["selector"]}' for i, a in enumerate(offered, 1))


def parse(reply, fmt):
    """Return (type, selector, value) or raise ValueError for a reply that does not follow the format."""
    if fmt == 'json':
        d = json.loads(reply)
        return d['action'].upper(), d['selector'], d.get('value')
    m = re.search(r'\[ACTION\]\s*\[(\w+)\][^\n]*\n\s*selector:\s*(\S+)(?:\n\s*value:\s*(.+))?', reply)
    if not m:
        raise ValueError('no [ACTION] block')
    return m[1].upper(), m[2], m[3].strip() if m[3] else None


def check(reply, fmt, offered=OFFERED):
    """Deterministic gate in front of the browser: the action must be one of the offered (type, selector) pairs."""
    try:
        typ, sel, value = parse(reply, fmt)
    except (ValueError, KeyError, json.JSONDecodeError) as e:
        return {'ok': False, 'reason': f'unparseable: {e}'}
    if not any(a['type'] == typ and a['selector'] == sel for a in offered):
        return {'ok': False, 'reason': f'{typ} {sel} is not in the offered list'}
    if typ == 'TYPE' and not value:
        return {'ok': False, 'reason': 'TYPE needs a value'}
    return {'ok': True, 'action': [typ, sel, value]}


def report(cases):
    """cases: dicts with format, valid_before, valid_after. Repair over invalid-before, damage over valid-before."""
    out = {}
    for fmt in sorted({c['format'] for c in cases}):
        cs = [c for c in cases if c['format'] == fmt]
        inv = [c for c in cs if not c['valid_before']]
        val = [c for c in cs if c['valid_before']]
        fixed = sum(1 for c in inv if c['valid_after'])
        broken = sum(1 for c in val if not c['valid_after'])
        out[fmt] = {'actions': len(cs), 'invalid_before': len(inv), 'repaired': fixed, 'repair_rate': round(fixed / len(inv), 3) if inv else None,
                    'valid_before': len(val), 'damaged': broken, 'damage_rate': round(broken / len(val), 3) if val else None,
                    'invalid_share_before': round(len(inv) / len(cs), 3), 'invalid_share_after': round((len(inv) - fixed + broken) / len(cs), 3)}
    allc = len(cases)
    inv_after = sum(1 for c in cases if not c['valid_after'])
    out['pooled'] = {'actions': allc, 'invalid_share_before': round(sum(1 for c in cases if not c['valid_before']) / allc, 3),
                     'invalid_share_after': round(inv_after / allc, 3)}
    return out


def synthetic_cases():
    """Synthetic evaluation: 200 actions per format, 60 invalid before the intervention.
    JSON format: 51 of 60 repaired, 7 of 140 valid damaged. Markdown format: 33 of 60 repaired, 7 of 140 damaged."""
    cases = []
    for fmt, repaired in (('json', 51), ('markdown', 33)):
        for i in range(60):
            cases.append({'format': fmt, 'valid_before': False, 'valid_after': i < repaired})
        for i in range(140):
            cases.append({'format': fmt, 'valid_before': True, 'valid_after': i >= 7})
    return cases
