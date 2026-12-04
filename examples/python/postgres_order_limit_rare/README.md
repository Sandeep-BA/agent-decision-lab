# Why PostgreSQL LIMIT Queries Can Scan Past Thousands of Rows

Author: **Sandeep Belgavi**.

Companion article: https://aicassindra.com/blogs/databases/postgres_order_by_limit_rare_filter.html

Use synthetic positional skew and `EXPLAIN (ANALYZE, BUFFERS)` to compare an ordered scan that filters rows one by one with an index that matches both the filter and the ordering.

## Prerequisites

- Python 3.13 and a fresh virtual environment.
- PostgreSQL 18 server binaries (`initdb`, `pg_ctl`, `postgres`). `psql` is not needed; the driver is `psycopg`, pinned in `requirements.txt`.
- Set `PG_BIN` to the binary directory (see `.env.example`; the file is a template and is not loaded automatically).

## Commands

```text
python -m pip install -r requirements.txt
python -m unittest -v          # offline checks of the recorded run; the live check is skipped without PG_BIN
export PG_BIN=/path/to/postgresql-18/bin
python -m unittest -v          # adds the live check against a disposable cluster
python -B demo.py              # prints the JSON summary
```

`demo.py` creates a new temporary cluster, binds it to 127.0.0.1 on a free port with trust authentication, loads `fixture.sql`, and always stops the server in `finally`. The temporary directory is removed afterwards.

## Fixture and expected output

`fixture.sql` creates 100,000 synthetic artifacts. `legacy_pending` rows exist only among the oldest 10,000, so a backward scan of the `created_at` index must pass every newer row before it finds one. The program asserts:

- the answer is artifact 10000, equal to a reference `max(artifact_id)` query, before and after the new index;
- an absent state returns no row;
- with the `(state, created_at)` index, the table access removes zero rows by filter.

`recorded-output.json` is one local run on PostgreSQL 18.4 (Windows laptop; three runs made, all with the same plans). The optimizer chose `artifact_probe_created` and removed 90,000 rows by filter before returning one row; after adding `artifact_probe_state_created` it removed none. Execution times were about 17-19 ms before and about 0.1 ms after. Treat the times as an illustration from one machine, not a benchmark; the plan shape and the filtered-row count are the point.

## Limitations

Disposable loopback PostgreSQL only. Another version, configuration or statistics sample may choose a different valid plan; record what actually ran. The fixture is deliberately skewed to show one mechanism, not to model a production distribution.

Views are my own and do not represent any employer, past or present.
