# Agents Overreach Without an Attacker: Measure Authorization Drift and Narrow What Tools Return

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Agents Overreach Without an Attacker: Measure Authorization Drift and Narrow What Tools Return* (https://aicassindra.com/blogs/llm_security/agent_authorization_drift_data_minimization.html).

`drift.py` checks agent trajectories against a per-task boundary (allowed tools, readable fields, allowed effects and the call that completes the task) and labels drift as data, tool, scope or time, following the dimensions defined in arXiv 2611.09113. `enforce()` applies the same boundary as a gateway would, and `scoped_tool()` returns only allowed fields.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: 4 of 6 synthetic runs drift (data in 2, tool in 3, scope in 2, time in 1); the whole-record read drifts at the first call; behind the gateway no run drifts and 5 of 6 still complete (the run that tried to send instead of draft does not).

## Limitations

Trajectories are synthetic and written for this example, not model runs, and the rules check declared field reads; a real system must log the fields each tool actually returned. All data is synthetic. Views are my own and do not represent any employer, past or present.
