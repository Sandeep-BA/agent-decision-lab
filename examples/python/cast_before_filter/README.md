# cast_before_filter

**Author: Sandeep Belgavi**

Companion to the guide *PostgreSQL Casts That Run Before the Filter Meant to Protect Them* on aicassindra.com
(https://aicassindra.com/blogs/databases/postgres_cast_evaluated_before_filter.html).

A key-value table holds page counts and titles in one text column. `probe_pg.py` runs fourteen queries that cast the value to `int` behind a filter, and records which succeed, which fail with 22P02, and the plan of the interesting ones.

All data is synthetic. No secrets are needed; `.env.example` holds no credentials.

Files: probe_pg.py, measured_pg.json, test_measured.py, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer, psycopg 3.3.11 and a PostgreSQL 16 or newer database (recorded on 18.4; `pg_input_is_valid` needs 16). Only temporary objects are created.

## Run

```
pip install -r requirements.txt
python -m unittest -v
PG_DSN="host=127.0.0.1 port=5432 user=postgres dbname=postgres" python probe_pg.py
```

## Expected output

`measured_pg.json`: the filter from a join, the expensive filter and the CASE around an aggregate fail with 22P02; every other counting query returns 588.

## Tests

Five tests: four read the recorded run, the fifth repeats it when `PG_DSN` is set.

## Limitations

- Plans depend on version, statistics and settings. A query that succeeds here can fail after the planner changes its mind; that is the subject.
- Integer casts only. Date, numeric and JSON casts follow the same rule but were not run.
- No timings are recorded.
