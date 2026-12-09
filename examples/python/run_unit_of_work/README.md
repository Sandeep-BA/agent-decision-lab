# run_unit_of_work

**Author: Sandeep Belgavi**

Companion to the guide *Stage the Writes of an Agent Run in a Unit of Work and Commit Them Once* on aicassindra.com
(https://aicassindra.com/blogs/system_design/agent_run_unit_of_work_commit.html).

An agent run for CASE-6201 at Belgavi's Book Store makes five writes: mark the return received, restock the copy,
credit the refund, add a case note and close the case. Geetha lowers the approved refund from 18.50 to 12.00 while
the run is thinking. The example runs the same plan two ways against an in-memory SQLite database:

- `run_per_tool`: every tool commits at once, as most agent runtimes do.
- `run_staged`: tools stage their statements in a `RunUnitOfWork`; one `commit()` checks the version of every row the
  run read and applies all changes in one short `BEGIN IMMEDIATE` transaction. `run_staged_with_rerun` reruns from
  fresh reads on a conflict instead of replaying the stale statements.

Files: `uow.py` (schema, unit of work, both runners, demo), `test_uow.py`, `expected_output.json` (output of `python uow.py`).

## Prerequisites

Python 3.11 or newer, standard library only (`sqlite3`). Tested with Python 3.13. No model or network is used.

## Run

```
python uow.py
python -m unittest -v
```

Expected results (also in `expected_output.json`):

| Scenario | Result |
| --- | --- |
| Per-tool commits, edit before write 3 | refund 18.50 credited; close writes 18.50 back over 12.00 |
| Staged, edit before write 3 | first commit raises `Conflict` and writes nothing; rerun credits 12.00 |
| Per-tool, crash before write 4 | return received, copy restocked, 18.50 credited, case still open, no note |
| Staged, crash before write 4 | database unchanged |

The tests crash the run before each of the five writes and assert the database is unchanged, apply a concurrent
edit and assert a conflict, and assert that the rerun uses the new amount.

## Limitations

- SQLite stands in for a real database. With PostgreSQL, put the version check in each `UPDATE ... WHERE version = $n`
  and treat zero updated rows as a conflict.
- The plan is replayed, not produced by a model; the point is what happens to the database, whatever the model chooses.
- External effects (payments, email) are not modelled. They belong in an outbox row written by the same commit.
- One concurrent editor and one row version; inserts that hit unique constraints are not covered.
