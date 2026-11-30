# A Timed-Out Tool Call May Already Have Taken Effect: Reconcile the Unknown Outcome Before an Agent Retries

Author: **Sandeep Belgavi**.

Original teaching example, companion to *A Timed-Out Tool Call May Already Have Taken Effect: Reconcile the Unknown Outcome Before an Agent Retries* (https://aicassindra.com/blogs/system_design/agent_tool_timeout_unknown_outcome_reconcile.html).

`example.py` holds a fake payment service that commits a refund and answers after the client's 5 s timeout, a naive tool that turns the timeout into an error a scripted agent retries, and the reconciling tool from the guide: a client reference derived from the case and purpose, an attempt journal, and a lookup by reference before any retry. No model is called; the "agent" is a two-attempt loop.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: the naive variant records 2 refunds for one request; the reconciling variant records 1 (R-5571) and answers the second request from the journal; with lookup unavailable the step stays `pending_reconciliation`.

## Limitations

In-process fake service with a fixed commit and reply order. Real services differ in lookup semantics, searchability delay and idempotency-key retention; check each one's documentation. All data is synthetic. Views are my own and do not represent any employer, past or present.
