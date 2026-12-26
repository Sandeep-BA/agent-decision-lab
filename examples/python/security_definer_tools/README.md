# security_definer_tools

**Author: Sandeep Belgavi**

Companion to the guide *Give the Agent Database Functions, Not Table Grants* on aicassindra.com
(https://aicassindra.com/blogs/system_design/agent_tools_security_definer_functions.html).

`probe_pg.py` creates two agent roles on PostgreSQL: one holds `select, update` on the refund table, the other holds only `execute` on `store.pay_refund`, a `SECURITY DEFINER` function that checks approval and a limit. It then records what each role can do, and shows how a caller's temporary table replaces an unqualified table name inside the function when `pg_temp` is not placed last in the function's `search_path`.

All data is synthetic. No secrets are needed; `.env.example` holds no credentials.

Files: probe_pg.py, measured_pg.json, test_measured.py, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer, psycopg 3.3.11 and a disposable PostgreSQL cluster with superuser access (recorded on 18.4). The probe creates and drops the database `agent_fn_probe` and the roles `store_owner`, `table_agent` and `function_agent`; it drops existing objects with those names first.

## Run

```
pip install -r requirements.txt
python -m unittest -v
PG_DSN="host=127.0.0.1 port=5432 user=postgres dbname=postgres" python probe_pg.py
PG_DSN="host=127.0.0.1 port=5432 user=postgres dbname=postgres" python -m unittest -v
```

## Expected output

`measured_pg.json`, 21 steps in order: the table role pays an unapproved case, the function role is refused, and a 900 refund against a limit of 500 passes only when a caller-owned temporary table shadows `limits`.

## Tests

Five tests: four read the recorded run, the fifth repeats it on your cluster when `PG_DSN` is set and compares every step.

## Limitations

- Password-less local logins; authentication, TLS and pooling are not covered.
- One function and one table. Row-level security is a separate control and is not used.
- The attack needs a caller who can create temporary tables, which PostgreSQL grants to PUBLIC on a database by default.
