# Reorder PostgreSQL Rows Safely With a Deferred Unique Constraint

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Reorder PostgreSQL Rows Safely With a Deferred Unique Constraint* (https://aicassindra.com/blogs/databases/postgres_deferred_unique_reorder.html).

`probe.py` runs the same reorder statements on PostgreSQL under three modes of `UNIQUE (list_id, position)`: NOT DEFERRABLE, DEFERRABLE INITIALLY IMMEDIATE and DEFERRABLE INITIALLY DEFERRED, one transaction per scenario, and records success or the SQLSTATE. It also records the default plan of the gap-closing UPDATE.

## Prerequisites

CPython 3.11 or newer. The recorded test needs nothing; `probe.py` and the live test need `pip install -r requirements-probe.txt` and a scratch PostgreSQL database (recorded on PostgreSQL 18.4). Copy `.env.example` and set `PG_DSN`.

## Commands

From this directory:

```text
python -m unittest -v test_example.py
PG_DSN="host=127.0.0.1 port=5432 user=postgres dbname=scratch" python probe.py recorded-postgresql-18.4.json
PG_DSN="host=127.0.0.1 port=5432 user=postgres dbname=scratch" python -m unittest -v test_example.py
```

## Expected output

`recorded-postgresql-18.4.json` and `.txt`. NOT DEFERRABLE: a one-statement shift and a one-statement swap fail with 23505; closing a gap succeeded with the default bitmap plan and failed when forced to a sequential scan after two earlier updates moved rows. DEFERRABLE INITIALLY IMMEDIATE: one-statement shift and swap succeed, a two-statement swap fails unless `SET CONSTRAINTS ... DEFERRED`. INITIALLY DEFERRED: the two-statement swap commits; a duplicate left behind fails at COMMIT. Both deferrable modes reject `ON CONFLICT (list_id, position)` and a foreign key to the constraint with 55000. The two-step negative offset works in every mode.

## Limitations

Scratch database only: the probe drops and recreates the tables `shelf` and `shelf_ref`. Row visiting order depends on the plan and on physical layout, so the gap-closing outcome under NOT DEFERRABLE can differ on your data. All data is synthetic. Views are my own and do not represent any employer, past or present.
