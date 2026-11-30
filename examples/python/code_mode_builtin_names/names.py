"""Refuse tool names that a code sandbox would resolve to a builtin instead of the tool.

Author: Sandeep Belgavi. Original teaching example. pydantic-ai v2.67.0 (PR 12698, released 10 November 2026)
added the same check to its CodeMode capability because its sandbox interpreter, Monty, resolves builtins before
host names; recorded-pydantic-monty-1.6.0.json shows that order, and CPython's opposite order, measured offline.
"""
import builtins
import json
import keyword

# The same reserved set pydantic-ai uses: the running interpreter's builtins. Hard keywords are caught separately;
# soft keywords such as match and case stay legal names, so a tool called match is accepted.
RESERVED = frozenset(dir(builtins))


def problems(name):
    out = []
    if not name.isidentifier():
        out.append('not a Python identifier, so generated code cannot call it')
    if name in keyword.kwlist:
        out.append('a Python keyword')
    elif name in RESERVED:
        out.append('a Python builtin; a builtins-first sandbox calls the builtin instead')
    if name.startswith('__'):
        out.append('dunder names are reserved')
    return out


def check(tool_names):
    report = {n: problems(n) for n in tool_names}
    seen = {}
    for n in tool_names:
        seen[n] = seen.get(n, 0) + 1
    for n, k in seen.items():
        if k > 1:
            report[n] = report[n] + [f'registered {k} times']
    return {n: p for n, p in report.items() if p}


def prefixed(tool_names, prefix):
    """Rename a toolset whose names you do not control, then check again."""
    mapping = {n: f'{prefix}_{n}' for n in tool_names}
    return mapping, check(list(mapping.values()))


TOOLS = ['fetch', 'list', 'open', 'dict', 'lookup_order', 'input', 'refund-status', 'match', 'lookup_order']


def build():
    mapping, after = prefixed(sorted(set(TOOLS)), 'shop')
    return {'checked': TOOLS, 'problems': check(TOOLS), 'prefixed': mapping, 'problems_after_prefix': after}


if __name__ == '__main__':
    print(json.dumps(build(), indent=1))
