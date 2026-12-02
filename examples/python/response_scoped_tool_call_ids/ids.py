"""Pair tool calls with results per response, and qualify IDs before another provider sees them.
Author: Sandeep Belgavi.

Some providers number tool calls per response (call_0, call_1, ...), so the same ID appears in
several responses of one conversation. Code that pairs calls and results by ID across the whole
history then pairs the wrong ones, or skips a call because "call_0 already has a result".
"""
import hashlib
import re

BASE62 = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'
# The tool_use.id pattern Claude on Bedrock enforces, as recorded in pydantic-ai PR #13128.
STRICT_ID = re.compile(r'^[a-zA-Z0-9_-]+$')


def scope_suffix(response_id, n=8):
    """The low-order n base62 digits of SHA-256(response ID), the same rule pydantic-ai 2.69.0 uses."""
    v = int.from_bytes(hashlib.sha256(response_id.encode()).digest(), 'big')
    out = ''
    for _ in range(n):
        v, r = divmod(v, 62)
        out += BASE62[r]
    return out


def qualify_colon(response_id, call_id):
    return f'{response_id}:{call_id}'


def qualify(response_id, call_id):
    return f'{call_id}_{scope_suffix(response_id)}'


def run_tools_cached_by_id(history, tools):
    """Naive executor: one result per call ID for the whole conversation."""
    cache, executed, results = {}, [], []
    for resp in history:
        for call in resp['calls']:
            if call['id'] not in cache:
                cache[call['id']] = tools[call['name']](**call['args'])
                executed.append(call['name'])
            results.append({'id': call['id'], 'for': call['name'], 'result': cache[call['id']]})
    return executed, results


def run_tools_scoped(history, tools):
    """Scoped executor: the key is (response id, call id)."""
    cache, executed, results = {}, [], []
    for resp in history:
        for call in resp['calls']:
            key = (resp['response_id'], call['id'])
            if key not in cache:
                cache[key] = tools[call['name']](**call['args'])
                executed.append(call['name'])
            results.append({'id': qualify(resp['response_id'], call['id']), 'for': call['name'], 'result': cache[key]})
    return executed, results


def pair_by_id(history, results):
    """How a history validator that ignores responses pairs results: the last result for an ID wins."""
    by_id = {r['id']: r for r in results}
    return [(c['name'], by_id[c['id']]['for']) for resp in history for c in resp['calls'] if c['id'] in by_id]
