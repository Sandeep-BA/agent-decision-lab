"""Which tool calls on the last model message still need to run. Author: Sandeep Belgavi.
A framework-free version of the rule LangChain 1.6.0 applies on every route into the tools node."""
from __future__ import annotations

def pending_tool_calls(messages: list[dict]) -> list[dict]:
    """messages: dicts with role 'ai' (tool_calls: [{id, name, args}]) or role 'tool' (tool_call_id)."""
    last_ai = next((m for m in reversed(messages) if m["role"] == "ai"), None)
    if last_ai is None:
        return []
    answered = {m["tool_call_id"] for m in messages if m["role"] == "tool"}
    return [c for c in last_ai.get("tool_calls", []) if c["id"] not in answered]

def route_to_tools(messages: list[dict], mode: str) -> list[list[dict]]:
    """Return the tasks the tools node would run. mode 'bare_edge' reproduces the pre-1.6.0 jump:
    one task with every call on the message. mode 'pending' dispatches one task per pending call."""
    last_ai = next((m for m in reversed(messages) if m["role"] == "ai"), None)
    if last_ai is None:
        return []
    if mode == "bare_edge":
        return [list(last_ai.get("tool_calls", []))]
    return [[c] for c in pending_tool_calls(messages)]

CASE_4471 = [
    {"role": "user", "content": "Refund CASE-4471 in full"},
    {"role": "ai", "tool_calls": [{"id": "c1", "name": "lookup_order", "args": {"case_id": "CASE-4471"}},
                                  {"id": "c2", "name": "issue_refund", "args": {"case_id": "CASE-4471", "amount": 900}}]},
    {"role": "tool", "tool_call_id": "c2", "content": "User rejected the tool call for issue_refund"},
]

if __name__ == "__main__":
    import json
    print(json.dumps({m: [[c["name"] for c in t] for t in route_to_tools(CASE_4471, m)] for m in ("bare_edge", "pending")}))
