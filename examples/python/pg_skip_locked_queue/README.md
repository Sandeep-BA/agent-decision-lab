# A PostgreSQL Job Queue With FOR UPDATE SKIP LOCKED: Claims, Crashed Workers and the Order You Give Up

Author: **Sandeep Belgavi**.

Original teaching example, companion to *A PostgreSQL Job Queue With FOR UPDATE SKIP LOCKED: Claims, Crashed Workers and the Order You Give Up* (https://aicassindra.com/blogs/databases/postgres_skip_locked_job_queue.html).

`model.py` is the deterministic queue model behind the interactive lab: plain `FOR UPDATE`, `SKIP LOCKED` in an open transaction, and committed lease claims with guarded or blind finishes and an attempt cap. `queue.sql` holds the guide's statements. `live_probe.py` creates a throwaway local cluster and measured `recorded_pg18.4.json` on PostgreSQL 18.4; the tests check that the model agrees with it.

## Prerequisites

CPython 3.11 or newer. The model, example and tests use the standard library only. The live probe needs PostgreSQL 18 binaries (`initdb`, `pg_ctl`) in `PG_BIN` and `pip install -r requirements.txt` (psycopg 3.2.10; exact environment in `requirements.lock.txt`).

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
PG_BIN=/path/to/pg/bin python live_probe.py > recorded.json   # optional
```

## Expected output

`expected.json`: model metrics for eight presets. In the recording, plain `FOR UPDATE` made the second worker wait and then return job 2; `SKIP LOCKED` gave jobs 1, 2 and 3 to three workers and nothing to a fourth; a killed backend freed its job at once; after a 2 s lease expired the job was re-claimed with attempts 2, a blind finish by the old worker updated 1 row and a guarded one 0 rows.

## Limitations

At most four connections on one machine, synthetic jobs; behaviour, not throughput. The model treats every statement as instantaneous. All data is synthetic. Views are my own and do not represent any employer, past or present.
