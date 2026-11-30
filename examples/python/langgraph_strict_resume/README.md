# LangGraph 1.2.20 Can Refuse a Stale Interrupt Answer: Strict Resume and Per-Answer Interrupt IDs

Author: **Sandeep Belgavi**.

Original teaching example, companion to *LangGraph 1.2.20 Can Refuse a Stale Interrupt Answer: Strict Resume and Per-Answer Interrupt IDs* (https://aicassindra.com/blogs/agents/langgraph_strict_resume_stale_interrupt.html).

`live_probe.py` builds a node that asks two questions and a graph with two parallel questions, answers the first question and retries the same answer, and tries an empty map, a bare value with two interrupts pending and an unknown id, in lenient and strict mode. `recorded_1.2.19.json` and `recorded_1.2.20.json` are its output. `model.py` is the rule model behind the interactive lab; the tests check it against both recordings.

## Prerequisites

CPython 3.11 or newer for the offline model and tests (standard library only). The live probe needs `pip install -r requirements-1.2.19.txt` or `requirements-1.2.20.txt` in separate virtual environments; the exact recorded environments are in the matching `.lock.txt` files.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
python live_probe.py > recorded.json   # optional, inside a venv with one langgraph version
```

## Expected output

`expected.json`: per preset metrics. Recorded: on 1.2.19 and on 1.2.20 without strict mode, the retried first answer completed the node with `email=yes`; with `__pregel_strict_resume` on 1.2.20 it raised `UnknownInterruptError` with reason `not_pending`, and the empty map and the bare value were refused with `empty_map` and `ambiguous`.

## Limitations

In-memory checkpointer, two small graphs. Subgraphs, RemoteGraph, static breakpoints and retry policies are not covered. The strict key is private in 1.2.20. All data is synthetic. Views are my own and do not represent any employer, past or present.
