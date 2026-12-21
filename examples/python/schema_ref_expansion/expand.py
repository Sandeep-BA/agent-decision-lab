"""Count what inlining JSON Schema $ref pointers costs, and inline them with a budget.

Author: Sandeep Belgavi. Original teaching example for aicassindra.com.

A tool's input schema may share definitions through $ref. Converting it for a model API that does not
accept $ref means copying every definition into each place that points at it. When a definition points
at another definition twice, every level doubles the copy. This module:

* builds the doubling schema used in the guide (`doubling_schema`),
* counts the expansions and the nodes of the inlined result without building it (`count`),
* inlines with a depth and expansion budget and fails closed (`inline`).

Standard library only. No model or network is used.
"""
from __future__ import annotations

import copy
import json
from functools import lru_cache


class BudgetExceeded(ValueError):
    """The schema needs more depth or expansions than the budget allows."""


def doubling_schema(levels: int, fan_out: int = 2) -> dict:
    """Return a schema whose level i refers to level i-1 `fan_out` times."""
    defs = {"L0": {"type": "string", "maxLength": 40}}
    for i in range(1, levels + 1):
        defs[f"L{i}"] = {
            "type": "object",
            "properties": {f"p{k}": {"$ref": f"#/$defs/L{i - 1}"} for k in range(fan_out)},
        }
    return {"type": "object", "properties": {"order": {"$ref": f"#/$defs/L{levels}"}}, "$defs": defs}


def _target(schema: dict, ref: str) -> dict:
    if not ref.startswith("#/$defs/"):
        raise ValueError(f"only local $defs references are handled: {ref}")
    return schema["$defs"][ref.split("/")[-1]]


def count(schema: dict) -> dict:
    """Expansions, deepest reference chain and node count of the fully inlined schema (exact)."""

    @lru_cache(maxsize=None)
    def cost(ref: str, stack: tuple = ()) -> tuple[int, int, int]:
        if ref in stack:
            return (0, 0, 1)  # a cycle is cut and replaced by one placeholder node
        return walk(json.dumps(_target(schema, ref), sort_keys=True), stack + (ref,))

    @lru_cache(maxsize=None)
    def walk(text: str, stack: tuple) -> tuple[int, int, int]:
        node = json.loads(text)
        return _walk(node, stack)

    def _walk(node, stack):
        if isinstance(node, dict):
            if isinstance(node.get("$ref"), str):
                e, d, n = cost(node["$ref"], stack)
                return (e + 1, d + 1, n)
            e = d = 0
            n = 1
            for k, v in node.items():
                if k == "$defs":
                    continue
                ce, cd, cn = _walk(v, stack)
                e, d, n = e + ce, max(d, cd), n + cn
            return (e, d, n)
        if isinstance(node, list):
            e = d = 0
            n = 1
            for v in node:
                ce, cd, cn = _walk(v, stack)
                e, d, n = e + ce, max(d, cd), n + cn
            return (e, d, n)
        return (0, 0, 1)

    e, d, n = _walk(schema, ())
    return {"expansions": e, "max_depth": d, "nodes": n}


def inline(schema: dict, max_depth: int = 32, max_expansions: int = 2048) -> dict:
    """Inline local $ref pointers. Raise BudgetExceeded before doing more work than allowed."""
    used = 0

    def go(node, stack, depth):
        nonlocal used
        if isinstance(node, dict):
            ref = node.get("$ref")
            if isinstance(ref, str):
                if ref in stack:
                    return {"type": "object", "description": "circular reference to " + ref.split("/")[-1]}
                if depth + 1 > max_depth:
                    raise BudgetExceeded(f"reference depth {depth + 1} exceeds {max_depth}")
                used += 1
                if used > max_expansions:
                    raise BudgetExceeded(f"more than {max_expansions} expansions")
                merged = copy.deepcopy(_target(schema, ref))
                merged.update({k: v for k, v in node.items() if k != "$ref"})
                return go(merged, stack | {ref}, depth + 1)
            return {k: go(v, stack, depth) for k, v in node.items() if k != "$defs"}
        if isinstance(node, list):
            return [go(v, stack, depth) for v in node]
        return node

    result = go(schema, frozenset(), 0)
    return result


def nodes(value) -> int:
    if isinstance(value, dict):
        return 1 + sum(nodes(v) for v in value.values())
    if isinstance(value, list):
        return 1 + sum(nodes(v) for v in value)
    return 1


def main():
    print("levels  expansions  depth  inlined nodes  json bytes (inlined)  json bytes (with $defs)")
    for levels in (4, 8, 10, 12, 16, 20, 30):
        s = doubling_schema(levels)
        c = count(s)
        size = len(json.dumps(inline(s, max_depth=64, max_expansions=10**6))) if c["expansions"] <= 10**5 else None
        print(f"{levels:>6}  {c['expansions']:>10}  {c['max_depth']:>5}  {c['nodes']:>13}  "
              f"{size if size is not None else 'not built':>20}  {len(json.dumps(s)):>23}")
    s = doubling_schema(12)
    try:
        inline(s)
    except BudgetExceeded as e:
        print("budget 32/2048, 12 levels:", e)


if __name__ == "__main__":
    main()
