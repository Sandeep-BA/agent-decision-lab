# soft_delete_visibility

**Author: Sandeep Belgavi**

Companion to the guide *Agent Tools and Soft-Deleted Rows: Put the Guard in the Database* on aicassindra.com
(https://aicassindra.com/blogs/system_design/agent_tools_soft_deleted_rows.html).

`model.py` replays eight agent and service operations against five synthetic cases (two soft-deleted) under each choice of read guard, unique index, soft-delete route and note guard, and counts deleted rows that reach tools, wrong counts, writes to deleted cases, blocked legitimate changes and restore conflicts. `probe_pg.py` measures the PostgreSQL behaviour the model encodes; `pg_measured.json` is its output on PostgreSQL 18.4. `vectors.json` holds all 128 input combinations, which the interactive lab must reproduce.

All data is synthetic (Belgavi's Book Store). No secrets are needed: `.env.example` is empty on purpose.

Files: model.py, probe_pg.py, pg_measured.json, vectors.json, test_model.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer, standard library only; recorded with Python 3.13.5 on Windows 11. Only `probe_pg.py` needs more: psycopg 3.2.10 (requirements.txt) and a scratch PostgreSQL 18 server.

## Run

```
python model.py
python model.py '{"readGuard": "rls", "noteGuard": "live_check", "unique": "partial", "deleteRoute": "service_function"}'
python -m unittest -v
pip install -r requirements.txt
python probe_pg.py "postgresql://user@localhost:5432/scratch" > pg_measured.json
```

## Expected output

```
list open cases                CASE-5101                                                  ok
count open cases               3                                                          wrong count
search customer Dinky          none                                                       ok
order ORD-702 with its case    order without a live case                                  ok
add note to CASE-5104          inserted                                                   write to deleted case
open new case for ORD-702      duplicate key on order_ref                                 legit change blocked
soft-delete CASE-5103          deleted_at set                                             ok
restore CASE-5102              restored                                                   ok
outcome writes_to_deleted_case {'leaks': 0, 'wrongCounts': 1, 'writesToDeleted': 1, 'failedLegit': 1, 'conflicts': 0}
```

## Tests

Ten tests: the guide table, the leak following the tool that forgot the filter, view and row security blocking the agent soft delete, the contained configuration, the measured PostgreSQL facts (partial index, foreign key past row security, WITH CHECK, security definer function, trigger), all 128 vectors and invalid input.

## Limitations

- Five cases and eight fixed operations; triggers other than the note check, ON DELETE actions, archive tables and replicas are not modelled.
- probe_pg.py drops and re-creates schema bs and role agent_tool; never point it at a real database.
- In the probe the security definer functions are owned by the connecting superuser; in production use the table owner and keep search_path pinned.
