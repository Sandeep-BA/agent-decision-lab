# Forcing a Tool Call on Every Turn Loops Forever: Reset Tool Choice After the Call

Author: **Sandeep Belgavi**.

Companion article: https://aicassindra.com/blogs/agents/forced_tool_choice_loop_reset.html

Two parts. `loop.py` is a framework-free agent loop with a scripted model that obeys the tool setting it receives, plus the rule that forces the case lookup exactly once. `sdk_probe.py` repeats the experiment with the OpenAI Agents SDK 0.26.2 and a scripted `Model` subclass, comparing `reset_tool_choice=True` and `False`. No provider is called in either part.

## Prerequisites

Python 3.11 or later. `loop.py` and its tests use the standard library. `sdk_probe.py` needs `openai-agents==0.26.2` from `requirements-sdk.txt`, installed in a separate virtual environment.

## Commands

```text
python demo.py
python -m unittest discover -v
python -m pip install -r requirements-sdk.txt
OPENAI_AGENTS_DISABLE_TRACING=1 python sdk_probe.py
```

The `.env.example` file is a template only and is not loaded automatically. No credentials are required.

## Fixtures and expected output

Framework-free loop: with the reset rule, 2 model calls and a final answer; without it, the loop stops at the 6-call limit with every request forced. SDK probe recorded on December 6, 2026 in `recorded-sdk-output.json`: reset on sends the forced setting then none (2 calls, final answer); reset off sends it six times and raises `MaxTurnsExceeded`.

## Limitations

The scripted model shows what the constraint implies, not how any particular model behaves. Provider names for the setting differ: a tool name or "required" in the OpenAI Agents SDK, `{"type": "tool"}` or `{"type": "any"}` in Claude, mode `ANY` in Gemini.

Views are my own and do not represent any employer, past or present.
