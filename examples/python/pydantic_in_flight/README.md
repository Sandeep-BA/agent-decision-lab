# Pydantic AI 2.79 Adds a Registry for Work That Outlives the Tool Call

Author: **Sandeep Belgavi**.

Companion article: https://aicassindra.com/blogs/agents/pydantic_ai_2_79_in_flight_registry.html

Tests that show what happens to background work a tool starts, with a bare asyncio task and with `ctx.in_flight.start(..., on_end="drain")` or `"cancel"`, using a deterministic `FunctionModel` and no provider.

## Prerequisites

Python 3.11 or later and `pydantic-ai-slim==2.79.0` (pinned). Install into a fresh virtual environment.

## Commands

```text
python -m pip install -r requirements.txt
python demo.py
python -m unittest discover -v
```

The `.env.example` file is a template only and is not loaded automatically. No credentials are required.

## Fixtures and expected output

Expected on 2.79.0: the bare task is still running when the run returns; drain work has finished and the run lasted at least 300 ms; cancel work was cancelled; `start(on_end="detach")` raises `UserError`. `recorded-output.txt` is the output of `demo.py` on December 5, 2026.

## Limitations

No provider calls and no durable engine. The registry is new in 2.79.0 and, per the upstream pull request, no built-in producer uses it yet; later releases may change built-in background tool behaviour.

Views are my own and do not represent any employer, past or present.
