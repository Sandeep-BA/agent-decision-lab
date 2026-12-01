# PostgreSQL Sequences Leave Gaps: Rollbacks, Caching and Crashes, and a Gapless Counter When You Need One

Author: **Sandeep Belgavi**.

Original teaching example, companion to *PostgreSQL Sequences Leave Gaps: Rollbacks, Caching and Crashes, and a Gapless Counter When You Need One* (https://aicassindra.com/blogs/databases/postgres_sequence_gaps_gapless_numbering.html).

`probe.py` reproduces the sources of gaps in PostgreSQL identity columns and sequences (rollback, ON CONFLICT, a failed insert, CACHE across sessions, commit order) and a gapless counter with its lock wait. `crash_probe.py` takes values, stops a disposable cluster with an immediate shutdown and reads the next value after recovery.

## Prerequisites

CPython 3.11 or newer. The recorded tests need only the standard library. The probes need a scratch PostgreSQL server and `pip install -r requirements-probe.txt` (psycopg 3.2.10). Recordings were made on PostgreSQL 18.4.

## Commands

From this directory:

```text
python -m unittest -v test_example.py
PG_DSN="host=127.0.0.1 port=5432 user=postgres dbname=postgres" python probe.py recorded-postgresql-18.4.json
PG_DSN="host=127.0.0.1 port=5432 user=postgres dbname=postgres" python -m unittest -v test_example.py
PG_BIN=/path/to/pg/bin PGDATA=/path/to/scratch/cluster PG_PORT=5432 python crash_probe.py recorded-crash-postgresql-18.4.json
```

## Expected output

`recorded-postgresql-18.4.json`: ids 1, 3 after a rollback; 1, 3, 5 after a conflicting ON CONFLICT; 1, 3, 5, 7 after a NOT NULL failure; CACHE 20 gives session a 1 and 2 while session b gets 21 and 22; a reader sees 9 before 8 commits; the counter gives invoices 1 and 2 across a rollback, and a second writer fails with 55P03 under a 300 ms lock_timeout. `recorded-crash-postgresql-18.4.json`: after an immediate shutdown the next value is 34 after 1 or 5, 67 after 40, and 53 after 1 with CACHE 20.

## Limitations

Run the probes only against a scratch database and a cluster you can stop; they drop and create tables and crash_probe.py shuts the server down. All data is synthetic. Views are my own and do not represent any employer, past or present.
