# tool_input_redaction

**Author: Sandeep Belgavi**

Companion to the guide *Pydantic AI 2.80: Arguments Added in a Tool Hook Reached the Browser as MCP App Input* on
aicassindra.com (https://aicassindra.com/blogs/agents/pydantic_ai_2_80_mcp_app_tool_input_leak.html).

An independent model of the pattern described in advisory GHSA-h696-j8vf-685g, without any framework. A model asks for a
`return_label` for a Belgavi's Book Store order. A server-side hook adds `api_key` before execution. Two UI adapters
build the "tool input" a page receives:

- `naive_tool_input` sends the executed arguments, so the hook's key reaches the page;
- `fixed_tool_input` starts from the model's own call, keeps only keys whose executed value is unchanged, and returns an
  empty input when the call cannot be identified (missing, or the id appears twice).

`canary_leaks` is the test the article recommends: add a random canary credential in the hook, capture every payload
the adapter emits (live stream event and stored message dump) and check that the canary appears in none.

Files: `leak.py`, `test_leak.py`, `expected_output.json` (output of `python leak.py`).

## Prerequisites

Python 3.11 or newer, standard library only. Tested with Python 3.13. Pydantic AI is not installed or called.

## Run

```
python leak.py
python -m unittest -v
```

Expected: the naive input contains `api_key`; the fixed input is `{"order_id": "ORD-7731", "city": "Pune"}`; after a
hook normalizes the city the fixed input drops `city`; an unknown or duplicated call id gives `{}`; the canary leaks
through the naive adapter only.

## Limitations

- This is not Pydantic AI code and does not reproduce its internals; it models the behaviour the advisory and the fix
  describe. To check an application, upgrade to 2.80.0 or later and run a canary test through your real UI adapter.
- The payload formats are simplified stand-ins for a streaming protocol and a message dump.
