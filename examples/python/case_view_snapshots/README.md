# Snapshot an Agent Case View With Its Projection Version, or a Code Change Serves Stale State

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Snapshot an Agent Case View With Its Projection Version, or a Code Change Serves Stale State* (https://aicassindra.com/blogs/system_design/agent_case_view_snapshot_projection_version.html).

`example.py` builds a synthetic 1,000-event stream for help-desk case `CASE-4127` (a refund requested at event 121 and issued at event 940), two projection versions (version 2 adds `pending_refunds`), snapshots that record `projection_version`, `last_seq` and a state hash, a naive loader and a version-checking loader, and a replay-equivalence test.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: read at event 930, a full replay folds 930 events and sees `RF-77` pending; a version 1 snapshot at 900 plus the 30-event tail shows nothing pending; the checked loader rebuilds; a version 2 snapshot is used and correct. Version 1 snapshots at 200 to 900 all mislead; version 2 passes replay equivalence at every 100th event.

## Limitations

An in-memory stream and pure fold functions; real event stores add concurrency control, serialization and storage formats. All data is synthetic. Views are my own and do not represent any employer, past or present.
