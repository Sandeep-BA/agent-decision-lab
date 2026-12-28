# agent_writes_triggers

**Author: Sandeep Belgavi**

Companion to the guide *An Agent Wrote One Row: What the Database Triggers Did Next* on aicassindra.com
(https://aicassindra.com/blogs/system_design/agent_writes_database_triggers.html).

`probe.py` creates four tables with four triggers and runs eight writes. For each it records the command tag, the returned row, the row counts per table and the result of the commit.

All data is synthetic. No secrets are needed; `.env.example` holds no credentials.

Files: probe.py, measured_pg.json, test_measured.py, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer. The probe needs psycopg 3.2.10 and a disposable PostgreSQL database (recorded on 18.4). It drops and creates the schema `trigger_demo`.

## Run

```
python -m unittest -v
pip install -r requirements.txt
PG_DSN="host=127.0.0.1 port=5432 user=postgres dbname=postgres" python probe.py
PG_DSN="host=127.0.0.1 port=5432 user=postgres dbname=postgres" python -m unittest -v
```

## Expected output

`measured_pg.json`: a held case and a missing case both report `UPDATE 0`; closing a case reports `UPDATE 1` and changes three tables; a rejected case fails at the commit.

## Tests

Six tests: five read the recorded run, one repeats it when `PG_DSN` is set.

## Limitations

- The per-table counts show how many rows changed, not which ones, and only in tables of this database.
- The view also holds counts of earlier transactions, so the probe takes the difference of two readings in one transaction.
- Synthetic triggers; no agent and no language model runs here.
