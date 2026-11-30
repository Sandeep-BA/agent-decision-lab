# SQLite Returns SQLITE_BUSY Despite busy_timeout When a Read Transaction Tries to Write

Author: **Sandeep Belgavi**.

Original teaching example, companion to *SQLite Returns SQLITE_BUSY Despite busy_timeout When a Read Transaction Tries to Write* (https://aicassindra.com/blogs/databases/sqlite_deferred_transaction_busy_upgrade.html).

`example.py` holds a deterministic 1 ms tick model of two SQLite connections and a runner that executes the same timeline against real SQLite with one thread per connection. `fixtures.json` holds seven timelines: read-then-write in both journal modes, BEGIN IMMEDIATE, a stale WAL snapshot, a busy timeout that expires or not, and a COMMIT waiting for a reader. The tests compare every statement outcome and the final stock between the model and real SQLite.

## Prerequisites

CPython 3.11 or newer with its bundled sqlite3 (recorded with CPython 3.13.5 and SQLite 3.49.1 on Windows 11). Nothing to install.

## Commands

From this directory:

```text
python example.py
python example.py --real
python -m unittest -v test_example.py
```

## Expected output

`expected.json` holds the model metrics; `python example.py --real` prints whether real SQLite agrees on each timeline (all seven matched on the recorded run).

## Limitations

Two connections and one row. Checkpoints, shared-cache mode, EXCLUSIVE transactions and network file systems are not modelled. The real runner uses wall-clock sleeps, so a heavily loaded machine can shift timings. All data is synthetic. Views are my own and do not represent any employer, past or present.
