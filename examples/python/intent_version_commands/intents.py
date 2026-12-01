"""Tell an agent's retry from its revised command. Author: Sandeep Belgavi.

Three receivers handle the same synthetic stream of refund commands from a re-planning agent:

- request_key: dedup on a key minted per request (a retry after a restart mints a new key).
- intent_key:  dedup on the intent id only (the first stored result is replayed for any later call).
- versioned:   intent id + version + payload fingerprint, with supersession only before the effect.

Effects are applied by a separate settle() step, like a payment job that runs later.
Standard library only. All data is synthetic.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field


def fingerprint(payload: dict) -> str:
    """Hash of the canonical JSON form: key order and whitespace do not matter, values do."""
    canon = json.dumps(payload, sort_keys=True, separators=(',', ':'))
    return hashlib.sha256(canon.encode('utf-8')).hexdigest()[:16]


@dataclass
class Record:
    intent_id: str
    version: int
    payload: dict
    fp: str
    state: str = 'pending'          # pending -> applied | superseded
    history: list = field(default_factory=list)


class VersionedReceiver:
    """Retry = same (intent, version, payload). Revision = higher version. Same version, new payload = refused."""

    name = 'versioned'

    def __init__(self):
        self.records: dict[str, Record] = {}
        self.effects: list[dict] = []

    def submit(self, cmd: dict) -> dict:
        iid, ver, payload = cmd['intent_id'], cmd['version'], cmd['payload']
        fp = fingerprint(payload)
        cur = self.records.get(iid)
        if cur is None:
            self.records[iid] = Record(iid, ver, payload, fp)
            return {'outcome': 'accepted', 'version': ver}
        if ver < cur.version:
            return {'outcome': 'refused_stale_version', 'current_version': cur.version}
        if ver == cur.version:
            if fp == cur.fp:
                return {'outcome': 'replayed', 'version': ver, 'state': cur.state}
            return {'outcome': 'refused_payload_mismatch', 'version': ver,
                    'detail': 'same intent version with a different payload; send a new version'}
        # ver > cur.version: a revision
        if cur.state == 'applied':
            return {'outcome': 'refused_already_applied', 'applied_version': cur.version,
                    'detail': 'the earlier version took effect; issue a correction as a new intent'}
        cur.history.append({'version': cur.version, 'fp': cur.fp, 'state': 'superseded'})
        cur.version, cur.payload, cur.fp = ver, payload, fp
        return {'outcome': 'superseded_previous', 'version': ver}

    def settle(self, intent_id: str | None = None) -> None:
        for r in self.records.values():
            if r.state == 'pending' and (intent_id is None or r.intent_id == intent_id):
                r.state = 'applied'
                self.effects.append({'intent_id': r.intent_id, 'version': r.version, **r.payload})


class IntentKeyReceiver:
    """Idempotency key = intent id. The first result is stored and replayed for every later call."""

    name = 'intent_key'

    def __init__(self):
        self.seen: dict[str, dict] = {}
        self.pending: list[dict] = []
        self.effects: list[dict] = []

    def submit(self, cmd: dict) -> dict:
        key = cmd['intent_id']
        if key in self.seen:
            return {'outcome': 'replayed', 'version': self.seen[key]['version']}
        self.seen[key] = {'version': cmd['version']}
        self.pending.append({'intent_id': key, 'version': cmd['version'], **cmd['payload']})
        return {'outcome': 'accepted', 'version': cmd['version']}

    def settle(self, intent_id: str | None = None) -> None:
        keep = []
        for p in self.pending:
            (self.effects if intent_id is None or p['intent_id'] == intent_id else keep).append(p)
        self.pending = keep


class RequestKeyReceiver(IntentKeyReceiver):
    """Idempotency key minted per request attempt by the caller; a restarted planner mints a new one."""

    name = 'request_key'

    def submit(self, cmd: dict) -> dict:
        key = cmd['request_key']
        if key in self.seen:
            return {'outcome': 'replayed', 'version': self.seen[key]['version']}
        self.seen[key] = {'version': cmd['version']}
        self.pending.append({'intent_id': cmd['intent_id'], 'version': cmd['version'], **cmd['payload']})
        return {'outcome': 'accepted', 'version': cmd['version']}


def run(receiver, script: list[dict]) -> dict:
    trace = []
    for step in script:
        if step['op'] == 'settle':
            receiver.settle(step.get('intent_id'))
            trace.append({'step': step['label'], 'op': 'settle'})
            continue
        res = receiver.submit(step)
        trace.append({'step': step['label'], 'intent_id': step['intent_id'], 'version': step['version'], **res})
    return {'receiver': receiver.name, 'trace': trace, 'effects': receiver.effects}


def score(result: dict, wanted: dict) -> dict:
    """wanted maps intent_id -> the amount the final plan intended (None if the agent withdrew it)."""
    by_intent: dict[str, list] = {}
    for e in result['effects']:
        by_intent.setdefault(e['intent_id'], []).append(e['amount'])
    duplicate = sum(max(0, len(v) - 1) for v in by_intent.values())
    wrong_amount = sum(1 for k, v in by_intent.items() if wanted.get(k) is not None and v and v[-1] != wanted[k] and len(v) == 1)
    correct = sum(1 for k, w in wanted.items() if by_intent.get(k) == [w])
    return {'refunds_paid': len(result['effects']), 'duplicate_refunds': duplicate,
            'stale_amount_paid': wrong_amount, 'intents_correct': correct, 'intents': len(wanted)}
