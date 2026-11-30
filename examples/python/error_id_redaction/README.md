# ADK Python Stops Returning Exception Text to A2A Peers and Trigger Callers: Error IDs and What Still Leaks

Author: **Sandeep Belgavi**.

Original teaching example, companion to *ADK Python Stops Returning Exception Text to A2A Peers and Trigger Callers: Error IDs and What Still Leaks* (https://aicassindra.com/blogs/adk/adk_python_trigger_a2a_error_text_redaction.html).

`example.py` is an original standard-library version of the error-id pattern: log the exception under a 12-character id, return a constant summary and the id, restore detail only with an explicit debug flag; plus an outgoing-payload scan for paths, secret-like environment names, traceback frames and `site-packages`. `live_probe.py` posts Pub/Sub push messages to ADK's `/trigger/pubsub` route with an agent that raises; `recorded_656696c.json`, `recorded_d61f428.json` and `recorded_d61f428_debug.json` are its output at the parent commit, at the fix, and at the fix with `ADK_DEBUG_ERRORS=1`.

## Prerequisites

CPython 3.11 or newer for the offline example and tests (standard library only). The live probe needs google-adk built from the commits named below (`requirements-live.txt`; the exact recorded environments are in `requirements-live-parent.lock.txt` and `requirements-live-fix.lock.txt`).

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
ADK_COMMIT=d61f428 python live_probe.py > recorded_d61f428.json   # optional, inside a venv with ADK at that commit
```

## Expected output

`expected.json`: the caller sees only `Tool execution failed.` and an id for three synthetic failures, the log keeps the path, and the scan flags a relayed `error_message` field. Recorded: the parent returned the configuration path in the HTTP detail; d61f428 returned `Agent processing failed. (error_id: ...)` with the same id in the log; the debug flag put the path back.

## Limitations

One Windows machine, ADK built from Git rather than a release, no model and no A2A peer; the A2A executor change is described from the diff, not measured. All data is synthetic. Views are my own and do not represent any employer, past or present.
