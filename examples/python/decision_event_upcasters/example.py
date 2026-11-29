"""Author: Sandeep Belgavi. Upcast stored agent decision events on read.

Original teaching example. The help desk of the fictional Belgavi's Book Store stores one
RefundDecided event per agent decision. Its shape changed with each prompt release:

  v1  {"amount": "12.50", "reason": "..."}                      amount as a string, no model data
  v2  {"amount_cents": 1250, "reason": "...", "model": "..."}    integer cents, model recorded
  v3  {"amount_cents": 1250, "reason_code": "...", "reason_text": "...",
       "model": {"id": "...", "prompt_version": "..."}, "evidence": [...]}

Stored events are never rewritten. Readers ask for the latest version and a chain of pure upcasters
lifts each event one version at a time. Facts the old event never recorded are marked unknown, never
recomputed by calling a model during replay.
"""
from __future__ import annotations

import copy
import json
import sys
from decimal import Decimal
from pathlib import Path

LATEST = 3
UNKNOWN = 'unknown-before-v3'
REASON_CODES = {'damaged on arrival': 'DAMAGED', 'wrong edition shipped': 'WRONG_ITEM', 'late delivery': 'LATE'}


def v1_to_v2(event: dict) -> dict:
    data = event['data']
    cents = int((Decimal(data['amount']) * 100).to_integral_value())
    return {**event, 'version': 2, 'data': {'amount_cents': cents, 'reason': data['reason'], 'model': None}}


def v2_to_v3(event: dict) -> dict:
    data = event['data']
    text = data['reason']
    model = data.get('model')
    return {**event, 'version': 3, 'data': {
        'amount_cents': data['amount_cents'],
        'reason_code': REASON_CODES.get(text.lower(), 'OTHER'),
        'reason_text': text,
        'model': {'id': model if model else UNKNOWN, 'prompt_version': UNKNOWN},
        'evidence': [],
    }}


UPCASTERS = {1: v1_to_v2, 2: v2_to_v3}


def upcast(event: dict, target: int = LATEST) -> dict:
    """Lift one stored event to the target version without mutating the stored copy."""
    version = event.get('version')
    if not isinstance(version, int) or version < 1:
        raise ValueError(f'event {event.get("id")}: missing or invalid version')
    if version > target:
        raise ValueError(f'event {event.get("id")}: version {version} is newer than this reader ({target}); upgrade the reader first')
    out = copy.deepcopy(event)
    while out['version'] < target:
        step = UPCASTERS.get(out['version'])
        if step is None:
            raise ValueError(f'event {event.get("id")}: no upcaster from version {out["version"]}')
        out = step(out)
    return out


def project(events: list[dict]) -> dict:
    """A read model: refund totals per case and how many decisions lack model provenance."""
    totals: dict[str, int] = {}
    without_provenance = 0
    for raw in events:
        e = upcast(raw)
        totals[e['case']] = totals.get(e['case'], 0) + e['data']['amount_cents']
        if e['data']['model']['prompt_version'] == UNKNOWN:
            without_provenance += 1
    return {'refund_cents_by_case': dict(sorted(totals.items())), 'decisions_without_prompt_version': without_provenance}


def main(argv: list[str]) -> int:
    events = json.loads(Path(__file__).with_name('events.json').read_text(encoding='utf-8'))
    for e in events:
        print(json.dumps(upcast(e)['data'], sort_keys=True))
    view = project(events)
    print(json.dumps(view, sort_keys=True))
    if '--write-expected' in argv:
        Path(__file__).with_name('expected.json').write_text(json.dumps(view, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
