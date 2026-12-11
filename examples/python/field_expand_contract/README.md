# field_expand_contract

**Author: Sandeep Belgavi**

Companion to the guide *Expand and Contract for Fields an Agent Writes: Gate the Contract Step on Drained Calls* on aicassindra.com
(https://aicassindra.com/blogs/system_design/agent_written_field_expand_contract.html).

A tool argument `contact` is split into `contact_email` and `contact_phone` with the expand and contract pattern in SQLite. `migrate.py` replays the same timeline twice: once contracting on a planned date, once contracting only when no old-shape write has been seen for the drain window.

Files: migrate.py, test_migrate.py, expected_output.json.

## Prerequisites

Python 3.11 or newer with SQLite 3.35 or newer (DROP COLUMN); tested with Python 3.13 and SQLite 3.49.1. Standard library only.

## Run

```
python migrate.py
python -m unittest -v
```

## Expected results

With the calendar gate there are 3 old-shape writes after expand (CASE-6205, CASE-6210, CASE-6211) and 2 already-approved calls are rejected after contract. With the drained gate 0 calls are rejected. Both runs backfill 3 rows.

## Tests

The tests check the recorded output, the split, the approved calls rejected under the calendar gate, that the drained gate keeps every write, that a pinned session is counted and that dual writes keep old readers working.

## Limitations

- Queued agent calls are simulated as a list; no agent framework or queue is used.
- SQLite stands in for a production database; lock behaviour during DDL differs.
