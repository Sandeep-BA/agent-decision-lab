# An updated_at Watermark Skips Rows That Commit Late: Incremental Extracts From PostgreSQL Measured

Author: **Sandeep Belgavi**.

Original teaching example, companion to *An updated_at Watermark Skips Rows That Commit Late: Incremental Extracts From PostgreSQL Measured* (https://aicassindra.com/blogs/databases/incremental_extract_updated_at_late_commit.html).

`model.py` is the rule model behind the interactive lab: changes with a start time, an `updated_at` stamp and a commit time, extracted every N seconds by four strategies (naive watermark, lookback, a watermark held below the oldest open transaction, and commit order). `pg_probe.py` reproduces the core case on a real PostgreSQL server with two writing sessions, an extractor and a `test_decoding` logical slot; `recorded_pg18.json` is its output on PostgreSQL 18.4 with psycopg 3.2.10 (the timestamps are the wall-clock times of the recording run).

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
python pg_probe.py "host=localhost port=5432 user=scratch dbname=scratch"   # optional; needs requirements-live.txt and a scratch database with wal_level=logical
```

## Expected output

`expected.json`: the naive watermark never delivers the change that committed late; a 30 s lookback also misses it (its stamp equals the boundary) and a 60 s lookback catches it with 7 repeated reads; the capped watermark catches it with 1; commit order delivers each change once; an idle transaction pins the capped watermark and causes 28 repeated reads; an application-clock stamp older than its transaction defeats the cap. On PostgreSQL 18.4 the naive extract missed the late row, lookback and the cap caught it, and the slot returned the two updates in commit order.

## Limitations

Whole-second times and one row per change. Real extracts also need a stable tie-breaker, deletes, and a plan for clock skew between writers. All data is synthetic. Views are my own and do not represent any employer, past or present.
