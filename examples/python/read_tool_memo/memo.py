"""Per-run memoization of read-only agent tool calls. Author: Sandeep Belgavi.

Synthetic Belgavi's Book Store tools and a recorded tool-call trace; no model is called.
"""
from __future__ import annotations

import copy
import json
from dataclasses import dataclass, field
from typing import Any, Callable


@dataclass(frozen=True)
class ToolSpec:
    name: str
    read_only: bool
    memoizable: bool          # False for polling tools whose answer is expected to change
    entities: Callable[[dict], set[str]]  # entity keys the call reads or writes


def canonical_key(tool: str, args: dict) -> str:
    """Tool name plus JSON with sorted keys and no whitespace. Values keep their types."""
    return tool + ":" + json.dumps(args, sort_keys=True, separators=(",", ":"))


def naive_key(tool: str, args: dict) -> str:
    """What a quick implementation often does: str() of the dict, which depends on key order."""
    return tool + ":" + str(args)


@dataclass
class RunMemo:
    specs: dict[str, ToolSpec]
    backend: Callable[[str, dict], Any]
    key_fn: Callable[[str, dict], str] = canonical_key
    invalidate_on_write: bool = True
    entries: dict[str, tuple[set[str], Any]] = field(default_factory=dict)
    backend_calls: int = 0
    hits: int = 0

    def call(self, tool: str, args: dict) -> Any:
        spec = self.specs[tool]
        if not spec.read_only:
            result = self._backend(tool, args)
            if self.invalidate_on_write:
                touched = spec.entities(args)
                self.entries = {k: v for k, v in self.entries.items() if not (v[0] & touched)}
            return result
        if not spec.memoizable:
            return self._backend(tool, args)
        key = self.key_fn(tool, args)
        if key in self.entries:
            self.hits += 1
            return copy.deepcopy(self.entries[key][1])
        result = self._backend(tool, args)
        if not (isinstance(result, dict) and result.get("error")):  # never memoize an error
            self.entries[key] = (spec.entities(args), copy.deepcopy(result))
        return result

    def _backend(self, tool: str, args: dict) -> Any:
        self.backend_calls += 1
        return self.backend(tool, args)


class BookStoreBackend:
    """In-memory stand-in for the services. refund_status changes after two polls."""

    def __init__(self):
        self.notes = {"CASE-6410": ["Customer Jenya reports a torn dust jacket."]}
        self.polls = 0

    def __call__(self, tool: str, args: dict) -> Any:
        if tool == "get_order":
            return {"order": args["order_id"], "title": "A Field Guide to Ferns", "paid": 18.5, "status": "delivered"}
        if tool == "get_return_policy":
            return {"category": args["category"], "days": 30, "damaged": "full refund or replacement"}
        if tool == "list_case_notes":
            return {"case": args["case_id"], "notes": list(self.notes[args["case_id"]])}
        if tool == "add_case_note":
            self.notes[args["case_id"]].append(args["text"])
            return {"ok": True, "count": len(self.notes[args["case_id"]])}
        if tool == "check_refund_status":
            self.polls += 1
            return {"case": args["case_id"], "refund": "settled" if self.polls >= 2 else "pending"}
        raise KeyError(tool)


SPECS = {
    "get_order": ToolSpec("get_order", True, True, lambda a: {"order:" + a["order_id"]}),
    "get_return_policy": ToolSpec("get_return_policy", True, True, lambda a: {"policy:" + a["category"]}),
    "list_case_notes": ToolSpec("list_case_notes", True, True, lambda a: {"case:" + a["case_id"]}),
    "add_case_note": ToolSpec("add_case_note", False, False, lambda a: {"case:" + a["case_id"]}),
    "check_refund_status": ToolSpec("check_refund_status", True, False, lambda a: {"refund:" + a["case_id"]}),
}

# A recorded trace of the tool calls one run made for CASE-6410 (synthetic). The model repeats
# reads, sometimes with the arguments in a different order.
TRACE = [
    ("get_order", {"order_id": "ORD-881", "include_items": True}),
    ("get_return_policy", {"category": "books"}),
    ("list_case_notes", {"case_id": "CASE-6410"}),
    ("get_order", {"include_items": True, "order_id": "ORD-881"}),
    ("get_return_policy", {"category": "books"}),
    ("get_order", {"order_id": "ORD-881", "include_items": True}),
    ("check_refund_status", {"case_id": "CASE-6410"}),
    ("add_case_note", {"case_id": "CASE-6410", "text": "Replacement offered; customer prefers refund."}),
    ("list_case_notes", {"case_id": "CASE-6410"}),
    ("get_return_policy", {"category": "books"}),
    ("get_order", {"include_items": True, "order_id": "ORD-881"}),
    ("check_refund_status", {"case_id": "CASE-6410"}),
    ("list_case_notes", {"case_id": "CASE-6410"}),
    ("get_order", {"order_id": "ORD-881", "include_items": True}),
]


def replay(mode: str) -> dict:
    """Replay TRACE. Modes: none, naive (str key, no invalidation), canonical_no_invalidate, canonical."""
    backend = BookStoreBackend()
    truth = BookStoreBackend()
    if mode == "none":
        memo = None
    else:
        memo = RunMemo(SPECS, backend,
                       key_fn=naive_key if mode == "naive" else canonical_key,
                       invalidate_on_write=(mode == "canonical"))
    stale = 0
    for tool, args in TRACE:
        expected = truth(tool, args)
        got = backend(tool, args) if memo is None else memo.call(tool, args)
        if got != expected:
            stale += 1
    calls = len(TRACE) if memo is None else memo.backend_calls
    hits = 0 if memo is None else memo.hits
    return {"mode": mode, "tool_calls": len(TRACE), "backend_calls": calls, "memo_hits": hits, "stale_results": stale}


if __name__ == "__main__":
    print(json.dumps([replay(m) for m in ("none", "naive", "canonical_no_invalidate", "canonical")], indent=2))
