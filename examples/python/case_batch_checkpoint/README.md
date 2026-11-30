# Run an Agent Over Thousands of Existing Cases as a Restartable Batch: Chunk Checkpoints, Item Keys and a Skip Limit

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Run an Agent Over Thousands of Existing Cases as a Restartable Batch: Chunk Checkpoints, Item Keys and a Skip Limit* (https://aicassindra.com/blogs/system_design/agent_restartable_case_batch.html).

`batch.py` runs a deterministic stand-in for an agent step over 500 synthetic help-desk cases in chunks. SQLite holds the checkpoint and the skip log, committed together once per chunk. The side effect (tagging the case in a help-desk system) goes to a separate `HelpDesk` object that does not roll back with SQLite and de-duplicates only when an item key is sent. A crash is injected after a chosen number of items, and the run restarts from the checkpoint.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: a crash after 263 items re-does 3, 13 or 63 model calls for chunks of 10, 50 or 200; without item keys the same number of cases are tagged twice, with keys none are; five malformed cases are skipped and logged; a skip limit of 3 stops the run at the fourth.

## Limitations

The help-desk system is an in-memory stand-in and the agent step is a stub. Real external systems differ in how long they remember idempotency keys. All data is synthetic. Views are my own and do not represent any employer, past or present.
