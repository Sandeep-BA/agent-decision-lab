# Two Batch Updates Deadlock on the Same Rows: PostgreSQL Lock Order, deadlock_timeout and Sorting Before You Lock

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Two Batch Updates Deadlock on the Same Rows: PostgreSQL Lock Order, deadlock_timeout and Sorting Before You Lock* (https://aicassindra.com/blogs/databases/postgres_deadlock_row_lock_order.html).

`model.py` is the rule model behind the interactive lab: transactions lock rows one at a time in the given (or sorted) order, wait in FIFO queues, run one deadlock check after `deadlock_timeout`, abort themselves with 40P01 when the check finds a cycle, and optionally retry. `pg_probe.py` measures the same situations on a real server with two sessions: opposite order with 1 s and 200 ms timeouts, a sorted `SELECT ... FOR UPDATE`, and two single UPDATE statements whose plans visit rows in opposite orders. `recorded_pg18.json` is its output on PostgreSQL 18.4 with psycopg 3.2.10.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install. The optional probe needs a disposable PostgreSQL server and `pip install -r requirements-live.txt`.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
python pg_probe.py "host=localhost port=5432 user=scratch dbname=scratch" > my_run.json   # optional; drops and recreates a table named order_lines
```

## Expected output

`expected.json` holds the metrics of nine presets: opposite order aborts T1 one timeout after it began waiting; sorting removes every deadlock; four unsorted batches with retries need 4 aborts and 12,120 ms of waiting, sorted ones none and 1,340 ms. Recorded on PostgreSQL 18.4: both opposite-order cases aborted T1 with 40P01 about one deadlock_timeout after it started waiting, the sorted cases committed both sessions, and the index-scan versus sequential-scan UPDATE pair deadlocked.

## Limitations

The model has one lock mode and no soft-deadlock handling; PostgreSQL does not promise which transaction it aborts. The probe timings are wall-clock and vary by machine. All data is synthetic. Views are my own and do not represent any employer, past or present.
