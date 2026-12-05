# Reorder Out-of-Order Agent Step Results With a Resequencer

Author: **Sandeep Belgavi**.

Companion article: https://aicassindra.com/blogs/system_design/agent_step_results_resequencer.html

A deterministic resequencer for numbered agent step results, with a gap timeout, a buffer capacity, a late-message policy and duplicate detection.

## Prerequisites

Python 3.11 or later. Standard library only; `requirements.txt` is intentionally empty of third-party packages.

## Commands

```text
python demo.py
python -m unittest discover -v
```

The `.env.example` file is a template only and is not loaded automatically. No credentials are required.

## Fixtures and expected output

Synthetic arrival orders for case CASE-4107 are defined in `demo.py`. The tests assert every row of the article timeline (capacity 5, gap timeout 4), the timeout 2 and capacity 2 boundaries, the lost-step pattern and duplicate handling. `demo.py` prints the release log as JSON.

## Limitations

One case, one message per tick, an in-memory buffer. No persistence across restarts and no queue client. The caller must call `expire()` from a timer when nothing arrives.

Views are my own and do not represent any employer, past or present.
