"""What convert_to_messages does with dumped messages in the installed langchain-core. Author: Sandeep Belgavi.

No model is called. Run: python probe.py > measured_VERSION.json
"""
import json
from importlib.metadata import version

from langchain_core.messages import (AIMessage, HumanMessage, ToolMessage, convert_to_messages, messages_from_dict,
                                     messages_to_dict)

USAGE = {"input_tokens": 120, "output_tokens": 30, "total_tokens": 150}


def tokens(messages):
    """The usual counter: sum the usage of all answers in a conversation."""
    return sum((getattr(m, "usage_metadata", None) or {}).get("total_tokens", 0) for m in messages)


def one(message):
    dumped = json.loads(json.dumps(message.model_dump()))
    back = convert_to_messages([dumped])[0]
    return {"equal": back == message, "additional_kwargs": sorted(back.additional_kwargs),
            "changed_fields": sorted(k for k in type(message).model_fields if getattr(back, k) != getattr(message, k))}


def attempt(raw):
    try:
        m = convert_to_messages([raw])[0]
        return {"usage_metadata": m.usage_metadata, "additional_kwargs": m.additional_kwargs}
    except Exception as e:
        return {"error": type(e).__name__, "about": str(e).splitlines()[1:2]}


def main():
    bad_call = {"type": "invalid_tool_call", "id": "call_1", "name": "find_case", "args": "{", "error": "bad JSON"}
    answer = AIMessage("The case is open.", id="a1", usage_metadata=USAGE)
    broken = AIMessage("", id="a2", invalid_tool_calls=[bad_call], usage_metadata=USAGE)
    talk = [HumanMessage("Is CASE-2001 open?", id="h1"), answer, HumanMessage("Thanks. Close it.", id="h2"), broken]
    dumped = json.loads(json.dumps([m.model_dump() for m in talk]))
    back = convert_to_messages(dumped)
    nested = {"type": "ai", "content": "Old answer.", "additional_kwargs": {"usage_metadata": USAGE}}
    out = {"langchain-core": version("langchain-core"),
           "round_trip": {"answer": one(answer), "answer with an invalid tool call": one(broken),
                          "human": one(HumanMessage("hi", id="1", name="Tanishka")),
                          "human with example": one(HumanMessage("hi", id="1", example=True)),
                          "tool result": one(ToolMessage("3 left", id="1", tool_call_id="c1", status="error", artifact={"rows": 3}))},
           "tokens": {"before": tokens(talk), "after convert_to_messages": tokens(back), "after messages_from_dict": tokens(messages_from_dict(json.loads(json.dumps(messages_to_dict(talk)))))},
           "invalid tool calls after conversion": len(back[3].invalid_tool_calls),
           "converted twice": tokens(convert_to_messages(json.loads(json.dumps([m.model_dump() for m in back])))),
           "inputs": {"role assistant with usage": attempt({"role": "assistant", "content": "ok", "usage_metadata": USAGE}),
                      "usage with only a total": attempt({"role": "assistant", "content": "ok", "usage_metadata": {"total_tokens": 150}}),
                      "usage as text": attempt({"role": "assistant", "content": "ok", "usage_metadata": "150"}),
                      "usage null": attempt({"role": "assistant", "content": "ok", "usage_metadata": None}),
                      "unknown key": attempt({"role": "assistant", "content": "ok", "case": "CASE-2001"}),
                      "saved with nested usage": attempt(nested)}}
    print(json.dumps(out, indent=1, sort_keys=False))


if __name__ == "__main__":
    main()
