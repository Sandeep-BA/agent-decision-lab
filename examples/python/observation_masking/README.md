# Mask Old Tool Observations Before Paying for Summaries: Agent Context Management Measured

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Mask Old Tool Observations Before Paying for Summaries: Agent Context Management Measured* (https://aicassindra.com/blogs/agents/agent_context_observation_masking.html).

`example.py` is a token cost model of one synthetic 44-turn agent run (fixed sizes for system prompt, task, reasoning, action and observations) under three context strategies: raw history, observation masking with a 10-turn window, and LLM summarization of 21 turns at a time keeping the last 10. It also sweeps the masking window and replays the summary strategy on a 52-turn run.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: masking uses 0.503 of raw input tokens and summarization 0.744 including one summarizer call; the 52-turn summarized run uses 0.979; the largest single context drops from 101,292 to 35,840 tokens with masking.

## Limitations

A calculation over invented token sizes, not a model run. It does not measure task success; arXiv 2508.21433 reports solve rates for real agents. All data is synthetic. Views are my own and do not represent any employer, past or present.
