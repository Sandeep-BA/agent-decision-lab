# batched_range_cleanup

**Author: Sandeep Belgavi**

Companion to the guide *A Cleanup DELETE That Times Out Never Catches Up: Temporal 1.33 Deletes Completed Tasks in Batches* on aicassindra.com
(https://aicassindra.com/blogs/databases/temporal_1_33_batched_range_delete_cleanup.html).

`range_cleanup.py` simulates a queue table that gains 4,000 completed tasks per checkpoint after a 40,000-task backlog. Each checkpoint deletes everything below the ack level under a budget counted in SQLite virtual-machine steps (a deterministic stand-in for a statement timeout). One-statement cleanup rolls back every time; committed batches of 2,000 rows drain the backlog.

Files: range_cleanup.py, test_range_cleanup.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer; recorded with Python 3.13 on Windows 11. Standard library only (sqlite3; recorded with SQLite 3.49.1). No Temporal code is used.

## Run

```
python range_cleanup.py
python range_cleanup.py --json
python -m unittest -v
```

## Expected output

```
sqlite 3.49.1; backlog=40000 new_per_round=4000 budget=200x1000 VM ops batch=2000
single   r1:44000* r2:48000* r3:52000* r4:56000* r5:60000* r6:64000* r7:68000* r8:72000*
batched  r1:34000* r2:28000* r3:22000* r4:16000* r5:10000* r6:4000* r7:0 r8:0
(* = attempt interrupted by the budget; numbers are rows still below the ack level)
```

## Tests

Four tests: the single statement never recovers after the backlog, batches keep their progress and drain it, the single statement is fine without a backlog, and an interrupted single statement deletes nothing.

## Limitations

- The budget is VM steps, not seconds; the crossover point depends on the SQLite build, the schema and the indexes.
- MySQL and PostgreSQL use different statements for batching (see the guide); their costs differ from SQLite.
- Synthetic rows.
