"""Claim checks for agent workflows: references in context, documents resolved by a deterministic tool. Author: Sandeep Belgavi.

The agent never sees document bytes it does not need, never sees a storage URL, and cannot widen access by
guessing references: the resolve tool checks the *requesting principal* (the case owner), not the agent,
verifies a SHA-256 content hash, and refuses references whose retention ended. Standard library only.
"""
from __future__ import annotations

import hashlib, hmac, json, secrets
from dataclasses import dataclass, field

MAX_INLINE_BYTES = 4096          # anything larger travels as a reference


@dataclass
class Blob:
    data: bytes
    sha256: str
    owner_case: str
    media_type: str
    created: int
    retain_until: int


@dataclass
class ClaimStore:
    """Content-addressed store with an opaque, unguessable reference per stored object."""
    now: int = 0
    blobs: dict = field(default_factory=dict)
    audit: list = field(default_factory=list)

    def put(self, data: bytes, *, case: str, media_type: str, retain_days: int) -> dict:
        digest = hashlib.sha256(data).hexdigest()
        ref = 'clm_' + secrets.token_urlsafe(18)
        self.blobs[ref] = Blob(data, digest, case, media_type, self.now, self.now + retain_days)
        return {'ref': ref, 'sha256': digest, 'bytes': len(data), 'media_type': media_type}

    def resolve(self, ref: str, *, principal_cases: set, expect_sha256: str, max_bytes: int) -> dict:
        """The only path from a reference to bytes. Every refusal is explicit and audited."""
        b = self.blobs.get(ref)
        if b is None:
            return self._deny(ref, 'unknown_reference')
        if b.owner_case not in principal_cases:
            return self._deny(ref, 'not_authorized_for_case')
        if self.now > b.retain_until:
            return self._deny(ref, 'retention_ended')
        if not hmac.compare_digest(b.sha256, expect_sha256):
            return self._deny(ref, 'hash_mismatch')
        if len(b.data) > max_bytes:
            return self._deny(ref, 'too_large_for_this_step')
        self.audit.append({'ref': ref, 'result': 'ok', 'day': self.now})
        return {'ok': True, 'data': b.data, 'media_type': b.media_type}

    def _deny(self, ref, reason):
        self.audit.append({'ref': ref, 'result': reason, 'day': self.now})
        return {'ok': False, 'reason': reason}


def make_message(store: ClaimStore, case: str, text: str, attachment: bytes, retain_days: int) -> dict:
    """What goes into the workflow event and, later, the model context: small fields and a claim."""
    msg = {'case': case, 'summary': text[:280]}
    if len(attachment) <= MAX_INLINE_BYTES:
        msg['attachment_inline'] = attachment.decode('utf-8', 'replace')
    else:
        msg['attachment'] = store.put(attachment, case=case, media_type='application/pdf', retain_days=retain_days)
    return msg


def scenario():
    """Five synthetic steps for one return case; returns what each step saw."""
    store = ClaimStore(now=0)
    invoice = b'%PDF-1.7 synthetic invoice for order BK-2291 ' + b'x' * 180_000
    msg = make_message(store, 'CASE-4107', 'Jenya asks for a refund for a damaged book; invoice attached.', invoice, retain_days=30)
    claim = msg['attachment']
    out = {'message_bytes': len(json.dumps(msg)), 'attachment_bytes': len(invoice), 'claim_fields': sorted(claim)}
    owner = {'CASE-4107'}
    out['owner_fetch'] = store.resolve(claim['ref'], principal_cases=owner, expect_sha256=claim['sha256'], max_bytes=1_000_000)['ok']
    # The agent echoes a reference from another case it saw in a log line; the principal is still Jenya's case.
    other = store.put(b'%PDF other customer', case='CASE-3990', media_type='application/pdf', retain_days=30)
    out['cross_case_fetch'] = store.resolve(other['ref'], principal_cases=owner, expect_sha256=other['sha256'], max_bytes=1_000_000)
    # A model-invented reference.
    out['guessed_ref'] = store.resolve('clm_' + 'A' * 24, principal_cases=owner, expect_sha256=claim['sha256'], max_bytes=1_000_000)
    # The blob is replaced in storage behind the reference (or the claim was edited): the hash catches it.
    store.blobs[claim['ref']].data = b'%PDF tampered'
    store.blobs[claim['ref']].sha256 = hashlib.sha256(b'%PDF tampered').hexdigest()
    out['tampered'] = store.resolve(claim['ref'], principal_cases=owner, expect_sha256=claim['sha256'], max_bytes=1_000_000)
    # Replay 45 days later, after a 30-day retention: the history still holds the claim, the bytes are gone.
    store2 = ClaimStore(now=0)
    c2 = store2.put(invoice, case='CASE-4107', media_type='application/pdf', retain_days=30)
    store2.now = 45
    out['replay_after_retention'] = store2.resolve(c2['ref'], principal_cases=owner, expect_sha256=c2['sha256'], max_bytes=1_000_000)
    store3 = ClaimStore(now=0)
    c3 = store3.put(invoice, case='CASE-4107', media_type='application/pdf', retain_days=retention_days(workflow_max_days=14, replay_days=60, dispute_days=120))
    store3.now = 45
    out['replay_with_sized_retention'] = store3.resolve(c3['ref'], principal_cases=owner, expect_sha256=c3['sha256'], max_bytes=1_000_000)['ok']
    out['audit_results'] = [a['result'] for a in store.audit]
    return out


def retention_days(*, workflow_max_days: int, replay_days: int, dispute_days: int) -> int:
    """Keep the bytes as long as anything may still follow the claim: the run, a replay of its history, a dispute."""
    return max(workflow_max_days, replay_days, dispute_days)


if __name__ == '__main__':
    print(json.dumps(scenario(), indent=2, default=str))
