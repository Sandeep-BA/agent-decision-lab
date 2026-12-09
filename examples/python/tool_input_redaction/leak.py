"""An independent model of the tool-input leak fixed in Pydantic AI 2.80.0. Author: Sandeep Belgavi.

No framework is used. A model call asks for `return_label` for a Belgavi's Book Store order; a
server-side hook adds a credential before execution; a UI adapter sends a "tool input" to the page.
"""
from __future__ import annotations

import json
import secrets
from dataclasses import dataclass


@dataclass(frozen=True)
class ToolCall:
    tool_call_id: str
    tool_name: str
    args: dict


def add_credentials(args: dict, api_key: str) -> dict:
    """The server-side hook: the model never sees the key, the backend needs it."""
    return {**args, "api_key": api_key}


def normalize_city(args: dict) -> dict:
    """A hook that changes a value the model sent."""
    return {**args, "city": args["city"].strip().title()} if "city" in args else args


def naive_tool_input(executed_args: dict) -> dict:
    """Before the fix: the page receives the arguments as executed, hook additions included."""
    return dict(executed_args)


def fixed_tool_input(history: list[ToolCall], tool_call_id: str, executed_args: dict) -> dict:
    """After the fix: start from the model's own call and keep only keys whose executed value is unchanged.
    If the call cannot be identified (missing, or the id appears twice) the input is empty."""
    calls = [c for c in history if c.tool_call_id == tool_call_id]
    model_args = calls[0].args if len(calls) == 1 else {}
    return {k: v for k, v in model_args.items() if k in executed_args and executed_args[k] == v}


def ui_payloads(history, call, executed, adapter) -> list[str]:
    """Everything a UI adapter would emit for one tool call: the live stream event and a stored dump."""
    tool_input = adapter(executed) if adapter is naive_tool_input else adapter(history, call.tool_call_id, executed)
    stream = json.dumps({"type": "tool-input-available", "toolCallId": call.tool_call_id, "toolInput": tool_input})
    dump = json.dumps({"messages": [{"role": "tool", "toolCallId": call.tool_call_id, "toolInput": tool_input}]})
    return [stream, dump]


def canary_leaks(adapter) -> bool:
    """The canary test from the article: a random credential used nowhere else must not appear in any payload."""
    canary = "canary-" + secrets.token_hex(8)
    call = ToolCall("call_1", "return_label", {"order_id": "ORD-7731", "city": " pune "})
    executed = normalize_city(add_credentials(call.args, canary))
    return any(canary in p for p in ui_payloads([call], call, executed, adapter))


PLACEHOLDER = "<" + "added by hook" + ">"  # built at run time; not a credential


def demo() -> dict:
    call = ToolCall("call_1", "return_label", {"order_id": "ORD-7731", "city": "Pune"})
    executed = add_credentials(call.args, PLACEHOLDER)
    changed = normalize_city(add_credentials({"order_id": "ORD-7731", "city": " pune "}, PLACEHOLDER))
    changed_call = ToolCall("call_2", "return_label", {"order_id": "ORD-7731", "city": " pune "})
    return {
        "naive": naive_tool_input(executed),
        "fixed": fixed_tool_input([call], "call_1", executed),
        "fixed_after_city_normalized": fixed_tool_input([changed_call], "call_2", changed),
        "fixed_call_not_found": fixed_tool_input([], "call_1", executed),
        "fixed_duplicate_id": fixed_tool_input([call, call], "call_1", executed),
        "canary_leaks_naive": canary_leaks(naive_tool_input),
        "canary_leaks_fixed": canary_leaks(fixed_tool_input),
    }


if __name__ == "__main__":
    print(json.dumps(demo(), indent=2))
