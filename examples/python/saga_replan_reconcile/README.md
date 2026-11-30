# When an Agent Re-Plans Mid-Saga, Reconcile Completed Steps Before the New Plan Runs

Author: **Sandeep Belgavi**.

Original teaching example, companion to *When an Agent Re-Plans Mid-Saga, Reconcile Completed Steps Before the New Plan Runs* (https://aicassindra.com/blogs/system_design/agent_replan_mid_saga_reconcile_steps.html).

`example.py` reconciles the steps an old saga plan already completed with a new plan an agent proposed. Each completed step is adopted, amended (compensate, then run the new version), compensated, or kept and escalated when it has no compensation. `fixtures.json` holds four Belgavi's Book Store cases; the script prints the decisions, the schedule, the net effect per intent and what a naive re-run would have done.

## Prerequisites

CPython 3.11 or newer (recorded with 3.13.5 on Windows 11). Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json` holds the decisions, schedule and net effects per scenario.

## Limitations

A planning model of one saga log. It does not run any service, model transaction boundaries, or handle steps still in flight; wait for those to settle before reconciling. All data is synthetic. Views are my own and do not represent any employer, past or present.
