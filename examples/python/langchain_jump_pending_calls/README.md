# langchain_jump_pending_calls

**Author: Sandeep Belgavi**

Companion to the guide *LangChain 1.6.0: jump_to Tools Now Runs Only Pending Tool Calls, and Middleware Order Still Matters* on aicassindra.com
(https://aicassindra.com/blogs/agents/langchain_1_6_jump_to_tools_pending_calls.html).

`probe_jump.py` builds a LangChain agent with a fake chat model, a human approval middleware and a custom middleware that jumps to the tools node. With LangChain 1.5.3 a refund the reviewer rejected still runs; with 1.6.0 it does not. With the middleware order reversed, no approval is asked and the refund runs on both versions. `pending.py` is a framework-free model of the pending-call rule.

Files: probe_jump.py, probe_output_langchain_1.5.3.json, probe_output_langchain_1.6.0.json, pending.py, test_pending.py, expected_output.json.

## Prerequisites

Python 3.11 or newer; tested with Python 3.13 on Windows. Pinned packages in requirements.txt. A fake chat model is used, so no API key is needed.

## Run

```
python -m venv .venv && . .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python probe_jump.py
python -m unittest -v
# before the fix: pip install langchain==1.5.3 and run probe_jump.py again
```

## Expected results

See the two recorded probe files. `pending.py` prints {"bare_edge": [["lookup_order", "issue_refund"]], "pending": [["lookup_order"]]}.

## Tests

The tests check that a rejected call is not pending, that a bare edge reruns it, one task per pending call, no tasks when nothing is pending, and the recorded probe outputs.

## Limitations

- The probe uses a fake model with scripted tool calls.
- Results were recorded with the pinned versions only.
