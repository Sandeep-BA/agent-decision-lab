# postgres_extended_statistics

**Author: Sandeep Belgavi**

Companion to the guide *PostgreSQL Extended Statistics for Correlated Columns: Dependencies, N-Distinct and MCV Measured* on aicassindra.com
(https://aicassindra.com/blogs/databases/postgres_extended_statistics_correlated_columns.html).

`stats_probe.py` builds a 200,000-row synthetic order table where subgenre decides genre (20 genres, 200 subgenres), then records planner estimates and actual rows for four queries with no extended statistics and with each kind of CREATE STATISTICS. Three recorded runs on PostgreSQL 18.4 are included.

Files: .env.example, stats_probe.py, probe_output_postgresql_18.4_run1.json, _run2.json, _run3.json, test_recorded_runs.py.

## Prerequisites

For the probe: a PostgreSQL 18 server you can create tables on, ideally a disposable one, and psycopg from requirements.txt. The tests need only Python 3.11 or newer.

## Run

```
pip install -r requirements.txt
PG_DSN="host=127.0.0.1 port=5432 user=me dbname=scratch" PROBE_OUT=my_run.json python stats_probe.py
python -m unittest -v test_recorded_runs.py
```

## Expected results

Without extended statistics the match query is estimated at about 50 rows (actual 1,000) and the group-by at 4,000 groups (actual 200). Dependencies estimate about 1,000 rows for both the possible and the impossible pair. N-distinct fixes only the group-by. An MCV list at the default target of 100 holds only half of the 200 pairs, so the match estimate was right in two runs and about 49 in the third; at target 200 every pair fits and the impossible pair is estimated at 1 row.

## Tests

The tests recompute the independence estimate from the table shape and check each recorded run against it.

## Limitations

- ANALYZE samples rows, so your estimates will differ slightly from the recorded ones.
- The probe drops and recreates the tables book_orders and order_lines in the target database.
- Execution times were too noisy on this small table to show that one plan is faster.
