# When a Compensation Fails: Retry It Idempotently, Park the Saga for Repair, and Keep the Agent Out of the Undo

Author: **Sandeep Belgavi**.

Original teaching example, companion to *When a Compensation Fails: Retry It Idempotently, Park the Saga for Repair, and Keep the Agent Out of the Undo* (https://aicassindra.com/blogs/system_design/agent_saga_compensation_failure_repair.html).

`saga.py` runs a book-order saga (reserve stock, buy a label, capture payment) whose fourth step fails, then undoes it under three policies: fire and forget, an agent that improvises an alternative remedy, and deterministic recovery with per-compensation idempotency keys, a status query after unknown outcomes and a repair state. Six orders, BB-1501 to BB-1506, each script one failure; an in-memory ledger records what actually happened.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`. Fire and forget marks 4 orders compensated while the ledger disagrees. The improvising agent leaves 3 inconsistent and returns money twice on BB-1503, where the reversal timed out after taking effect. Deterministic recovery leaves none inconsistent, returns money twice on none, and parks BB-1504 and BB-1506 for repair after running their other compensations.

## Limitations

Scripted in-memory fakes with immediate retries; a real orchestrator needs durable state, backoff and an operator queue. All data is synthetic. Views are my own and do not represent any employer, past or present.
