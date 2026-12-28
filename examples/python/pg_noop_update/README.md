# pg_noop_update

**Author: Sandeep Belgavi**

Companion to the guide *PostgreSQL Updates That Change Nothing Still Write Every Row* on aicassindra.com
(https://aicassindra.com/blogs/databases/postgres_noop_update_still_writes.html).

`probe.py` syncs a table of 100,000 books from a feed in which 1,000 books changed, in eight ways. It records the command tag, WAL volume, table and index size, and whether an unchanged row was rewritten.

All data is synthetic. No secrets are needed; `.env.example` holds no credentials.

Files: probe.py, measured_pg.json, test_measured.py, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer. The probe needs psycopg 3.2.10 and a disposable PostgreSQL database (recorded on 18.4) with a role that may run CHECKPOINT. It drops and creates the schema `noop_demo`.

## Run

```
python -m unittest -v
pip install -r requirements.txt
PG_DSN="host=127.0.0.1 port=5432 user=postgres dbname=postgres" python probe.py
PG_DSN="host=127.0.0.1 port=5432 user=postgres dbname=postgres" python -m unittest -v
```

## Expected output

`measured_pg.json`: the plain update wrote 32.64 MB of WAL and doubled the table; the same update with `IS DISTINCT FROM` wrote 0.39 MB.

## Tests

Six tests: five read the recorded run, one repeats it when `PG_DSN` is set and compares row counts exactly and WAL within 20 percent plus 0.5 MB.

## Limitations

- Each run starts right after a checkpoint, so WAL contains full-page images. Other moments give smaller numbers.
- Autovacuum is off for the table, narrow rows, one session.
- Duration was not measured.
