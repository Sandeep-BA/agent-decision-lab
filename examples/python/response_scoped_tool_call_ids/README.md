# Tool Call IDs Can Repeat Across Responses: Pair Calls With Results per Response and Qualify IDs Before Switching Providers

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Tool Call IDs Can Repeat Across Responses: Pair Calls With Results per Response and Qualify IDs Before Switching Providers* (https://aicassindra.com/blogs/agents/response_scoped_tool_call_ids.html).

`ids.py` shows what happens when a provider numbers tool calls per response. In `example.py` a help-desk agent at Belgavi's Book Store handles CASE-2207 over two model responses; both contain a call named `call_0` (first `lookup_order`, then `issue_refund`). A tool executor that caches results by call ID returns the lookup result for the refund call and never issues the refund; one keyed by response and call ID runs all three calls. It then compares two ways of making IDs unique before another provider sees the history: the colon form `{response_id}:{call_id}`, which a strict `^[a-zA-Z0-9_-]+$` pattern rejects, and `{call_id}_{8 base62 characters}`, which passes. `ids.py` uses the same suffix rule as pydantic-ai 2.69.0; `live_probe.py` checks that against the installed library.

## Prerequisites

CPython 3.11 or newer. `ids.py`, `example.py` and the tests use the standard library only. The optional live probe needs `pydantic-ai-slim==2.69.0` (exact environment in `requirements.lock.txt`). No model or provider is called, and no credentials are needed.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
pip install -r requirements.lock.txt && python live_probe.py   # optional
```

## Expected output

`expected.json`: the ID-keyed executor runs `lookup_order` twice, issues 0 refunds and pairs the first lookup with the refund result; the scoped executor issues 1 refund. Raw IDs are not unique; colon-qualified IDs are unique but fail the strict pattern; suffix-qualified IDs are unique and pass. `recorded_pydantic_ai_2.69.0.txt`: the library's `qualify_tool_call_id` gives the same IDs as `ids.py` (for example `call_0_gf8BbhGy`), restores the raw ID, also restores the old colon form, and `DEFAULT_PROFILE` has the flag set to `False`.

## Limitations

Two synthetic responses and in-process tools; no provider is contacted. The live probe imports a private module (`pydantic_ai.models._tool_call_ids`), which may move in later releases. All data is synthetic. Views are my own and do not represent any employer, past or present.
