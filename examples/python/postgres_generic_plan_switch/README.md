# postgres_generic_plan_switch

**Author: Sandeep Belgavi**

Companion to the guide *PostgreSQL Prepared Statements Switch to a Generic Plan After Five Runs* on aicassindra.com
(https://aicassindra.com/blogs/databases/postgres_generic_plan_switch_plan_cache_mode.html).

`plan_switch_probe.py` creates a throwaway PostgreSQL cluster in a temporary folder, loads a skewed synthetic table of 200,000 help-desk cases for Belgavi's Book Store (20 recent `escalated` rows, every tenth other row `open`, the rest `closed`), and runs one prepared statement repeatedly under `plan_cache_mode` `auto`, `force_custom_plan` and `force_generic_plan`. For each execution it records the plan shape, whether the plan was generic, the rows, the planner's estimate, the execution time and the `generic_plans` / `custom_plans` counters from `pg_prepared_statements`. Two queries are used: a count by status, and the ten oldest cases in a status (`ORDER BY opened_on LIMIT 10`). The last scenario adds a composite index on `(status, opened_on)`.

Files: plan_switch_probe.py, test_plan_switch.py, recorded_plans.json, recorded_output.txt, requirements.txt, .env.example.

## Prerequisites

- PostgreSQL 16 or newer server binaries (`initdb`, `pg_ctl`); recorded with PostgreSQL 18.4 on Windows 11.
- Python 3.11 or newer with the pinned `psycopg` packages: `python -m pip install -r requirements.txt` (recorded with Python 3.13 and psycopg 3.2.10).

The probe starts its own cluster on a free port bound to 127.0.0.1 with trust authentication, and deletes it afterwards. It never connects to an existing server. Automatic preparation in psycopg is turned off (`prepare_threshold=None`), so only the explicit `PREPARE` is used.

## Run

```
python plan_switch_probe.py --bin "C:/path/to/postgresql/bin" --json recorded_plans.json
python -m unittest -v
PG_BIN="C:/path/to/postgresql/bin" python -m unittest -v
```

## Expected results

`limit_auto_common_first` (five `closed` runs, then `escalated`): runs 1 to 5 are custom plans (counters 0,1 to 0,5). Run 6 switches to the cached generic plan, estimated at 66,667 rows, and the `escalated` lookups take about 60 to 64 ms. With `force_custom_plan`, the same lookups use the status index and take well under 1 ms. Starting with five `escalated` runs does not prevent the switch for this query. The count query started with the rare value stays on custom plans for all eight runs. With the composite index, the generic plan uses it and the rare lookups take about 0.1 ms. Timings vary by machine; plan choices and counters should not.

## Tests

Six tests read the recording: the switch after five custom plans, the slow generic plan for the rare value, the rare-first LIMIT case, the count query staying custom, `force_custom_plan` never caching a generic plan, and the composite index. A seventh test, run when `PG_BIN` is set, runs the probe against a fresh cluster and checks that every scenario makes the same generic or custom choices as the recording.

## Limitations

- One synthetic table and one machine; the cost comparison that decides the switch depends on your statistics and settings.
- Parallel query is turned off in the probe to keep plan shapes stable.
- Drivers differ in when they prepare statements; check yours before assuming a statement is prepared.
