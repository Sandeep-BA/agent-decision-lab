"""Why a field hidden from repr still reaches a trace, and a serializer that masks it. Standard library only.

Author: Sandeep Belgavi. Original teaching example. It mirrors the shape of google/adk-python
issue 7311 (fixed 13 November 2026) with dataclasses instead of pydantic: field(repr=False)
hides a value from repr(), and dataclasses.asdict() still returns it, the same way
pydantic's model_dump() renders a Field(repr=False). Canary secrets are built at run time and
are not real credentials.
"""
from __future__ import annotations

import dataclasses
import json
import uuid
from dataclasses import dataclass, field

REDACTED = '<redacted>'
SECRET_KEYS = {'access_token', 'refresh_token', 'client_secret', 'id_token', 'password', 'api_key'}


@dataclass
class OAuthCredential:
    client_id: str
    client_secret: str = field(repr=False)
    access_token: str = field(repr=False)
    refresh_token: str = field(repr=False)


@dataclass
class ToolCall:
    tool: str
    case: str
    credential: OAuthCredential


CREDENTIAL_TYPES = (OAuthCredential,)


def canaries() -> dict:
    tag = uuid.uuid4().hex[:8]
    return {k: 'canary-%s-%s' % (k.replace('_', '-'), tag) for k in ('client_secret', 'access_token', 'refresh_token')}


def make_call(c: dict) -> ToolCall:
    return ToolCall('supplier_portal_lookup', 'CASE-7104', OAuthCredential('bookstore-agent', **c))


def naive_serialize(obj) -> str:
    """What a telemetry helper often does: turn models into dicts, then JSON."""
    def default(o):
        if dataclasses.is_dataclass(o):
            return dataclasses.asdict(o)
        return '<not serializable>'
    return json.dumps(obj, default=default)


def _mask(value):
    if isinstance(value, CREDENTIAL_TYPES):
        return REDACTED                                    # by declared type
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return {f.name: _mask(getattr(value, f.name)) for f in dataclasses.fields(value)}
    if isinstance(value, dict):
        return {k: (REDACTED if k in SECRET_KEYS else _mask(v)) for k, v in value.items()}  # by shape
    if isinstance(value, (list, tuple)):
        return [_mask(v) for v in value]
    return value


def masked_serialize(obj) -> str:
    """Walk the live objects before dumping, so the credential type is still known."""
    return json.dumps(_mask(obj), default=lambda o: '<not serializable>')


class InMemoryExporter:
    """Stands in for an OpenTelemetry in-memory span exporter: records attributes as they would be exported."""
    def __init__(self):
        self.spans = []

    def record(self, name: str, attributes: dict):
        self.spans.append({'name': name, 'attributes': dict(attributes)})


def leaks(exporter: InMemoryExporter, secrets: dict) -> list:
    out = []
    for s in exporter.spans:
        for key, value in s['attributes'].items():
            for name, secret in secrets.items():
                if secret in str(value):
                    out.append([s['name'], key, name])
    return out


def scan_stored_spans(lines, extra_keys=()):
    """Search exported span JSON lines for secret-named keys holding a value; for incident response."""
    keys = SECRET_KEYS | set(extra_keys)
    hits = []
    for i, line in enumerate(lines):
        def walk(v, path):
            if isinstance(v, dict):
                for k, x in v.items():
                    if k in keys and isinstance(x, str) and x and x != REDACTED:
                        hits.append([i, path + '.' + k])
                    walk(x, path + '.' + k)
            elif isinstance(v, list):
                for j, x in enumerate(v):
                    walk(x, '%s[%d]' % (path, j))
            elif isinstance(v, str) and v[:1] in '{[':
                try:
                    walk(json.loads(v), path)
                except ValueError:
                    pass
        walk(json.loads(line), '$')
    return hits


def run() -> dict:
    secrets = canaries()
    call = make_call(secrets)
    out = {'repr_shows_secret': any(s in repr(call) for s in secrets.values())}
    naive, masked = InMemoryExporter(), InMemoryExporter()
    naive.record('execute_tool', {'tool.call.args': naive_serialize(call)})
    masked.record('execute_tool', {'tool.call.args': masked_serialize(call)})
    # A credential that arrives as a plain dict (a tool response) has no type to check; the shape rule masks it.
    response = {'status': 'ok', 'token': {'access_token': secrets['access_token'], 'expires_in': 3600}}
    naive.record('tool_response', {'tool.response': naive_serialize(response)})
    masked.record('tool_response', {'tool.response': masked_serialize(response)})
    out['naive_leaks'] = sorted(map(tuple, leaks(naive, secrets)))
    out['masked_leaks'] = sorted(map(tuple, leaks(masked, secrets)))
    stored = [json.dumps(s) for s in naive.spans]
    out['scan_of_naive_export'] = scan_stored_spans(stored)
    out['scan_of_masked_export'] = scan_stored_spans([json.dumps(s) for s in masked.spans])
    out['ordinary_token_key_kept'] = json.loads(masked_serialize({'token_count': 12}))['token_count'] == 12
    out['naive_leaks'] = [list(x) for x in out['naive_leaks']]
    out['masked_leaks'] = [list(x) for x in out['masked_leaks']]
    return out
