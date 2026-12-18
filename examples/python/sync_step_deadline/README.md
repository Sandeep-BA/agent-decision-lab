# sync_step_deadline

**Author: Sandeep Belgavi**

Companion to the guide *LangGraph 1.3.4 Deprecates step_timeout on invoke(): A Sync Deadline Cannot Stop a Running Node* on aicassindra.com
(https://aicassindra.com/blogs/agents/langgraph_1_3_4_sync_step_timeout_running_node.html).

`deadline_probe.py` runs a one-node LangGraph graph with `step_timeout=0.25` seconds and a node that needs 1 second, three ways: a sync node under `invoke()`, a sync node under `ainvoke()` and an async node under `ainvoke()`. It records when the caller got control back, when the awaiting coroutine saw the TimeoutError, whether the node finished anyway and which warnings were raised.

Files: deadline_probe.py, test_deadline_probe.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer; recorded with Python 3.13 on Windows 11. langgraph 1.3.4 (pinned in requirements.txt; installed with `uv pip install --exclude-newer 2026-12-18T23:59:59Z`, which resolved langgraph-checkpoint 4.4.1 and langchain-core 1.9.5). No model is called.

## Run

```
python -m pip install -r requirements.txt
python deadline_probe.py
python -m unittest -v
```

## Expected output

```
invoke_sync_node     await_raised=- caller_back=1.01s outcome=TimeoutError   node_finished=1.01 warnings=LangGraphDeprecatedSinceV13
ainvoke_sync_node    await_raised=0.29 caller_back=1.03s outcome=TimeoutError   node_finished=1.03 warnings=-
ainvoke_async_node   await_raised=0.27 caller_back=0.27s outcome=TimeoutError   node_finished=None warnings=-
```

## Tests

Four tests with generous timing bounds: invoke() returns only after the sync node finishes and warns with LangGraphDeprecatedSinceV13; ainvoke() raises near the deadline while a sync node still finishes; ainvoke() cancels an async node; a node that fits its deadline returns normally.

## Limitations

- Timings are wall clock and vary by tens of milliseconds.
- The probe uses `time.sleep` and `asyncio.sleep` as stand-ins for a blocking client call and an async client call.
- Behaviour of later LangGraph releases (1.4 is announced to raise on the sync path) is not measured here.
