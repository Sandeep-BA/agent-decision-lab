# Accept Agent Work Through a Falsifier and a Reviewer That Never Saw the Author Notes

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Accept Agent Work Through a Falsifier and a Reviewer That Never Saw the Author Notes* (https://aicassindra.com/blogs/system_design/agent_work_falsifier_clean_context_review.html).

`pipeline.py` accepts agent-written code for a stock reconciliation task only through a falsifier the producer cannot edit (a pinned test suite checked by SHA-256, plus a known-answer day read through the real ledger reader) and then builds a review packet from an allowlist of fields, so the producer's notes never reach the reviewer. Five synthetic submissions run through it, and 200 seeded property cases show what the pinned falsifier does not cover.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: S1 (correct) and S4 (clamps stock at zero) pass the pinned falsifier and reach review; S2 (skips returns) fails a pinned case and the known-answer day; S3 (same code with the returns test removed) also fails the suite hash; S5 (stubbed ledger) fails every pinned case. No review packet contains producer notes. The property cases include 74 oversold days; S4 fails 83 of 200 of them, S1 none.

## Limitations

The candidates are fixed functions written for the example, the review step only builds the packet, and the property cases need a reference implementation. No model is called. All data is synthetic. Views are my own and do not represent any employer, past or present.
