# LangGraph 1.2.19 to 1.2.21 Dropped Child Graph Messages From Subgraph Streams: Test the Stream, Not Only the Result

Author: **Sandeep Belgavi**.

Original teaching example, companion to *LangGraph 1.2.19 to 1.2.21 Dropped Child Graph Messages From Subgraph Streams: Test the Stream, Not Only the Result* (https://aicassindra.com/blogs/agents/langgraph_child_thread_stream_events.html).

`model.py` reproduces which streamed `messages` events reach a caller when a LangGraph child graph runs inside a node, for releases 1.2.18, 1.2.19 to 1.2.21 and 1.2.22, and how a consumer files them by namespace or by node metadata. `probe.py` is the offline measurement with a fake chat model; `recorded/` holds its output and a `pip freeze` for each release. The interactive lab on aicassindra.com runs the same model in the browser.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install for `example.py` and the tests. To rerun the probe for a release, create a virtual environment and `pip install -r recorded/freeze-<version>.txt`; it calls no provider.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: on 1.2.22 a child with its own `thread_id` streams 7 of 7 chunks under namespace `()`, so a namespace consumer files all 7 in the parent bubble and node routing files them correctly; on 1.2.19 to 1.2.21 none arrive and only the whole delegate message does, while a final-result check passes; 1.2.18 leaks 7 chunks into a stream without subgraphs.

## Limitations

Synchronous child, stream_mode messages and Python only; tools events, checkpoint_id and async paths are not measured. All data is synthetic. Views are my own and do not represent any employer, past or present.
