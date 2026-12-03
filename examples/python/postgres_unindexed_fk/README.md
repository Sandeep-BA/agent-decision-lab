# PostgreSQL Unindexed Foreign Key Probe

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Unindexed Foreign Keys Make PostgreSQL Parent Deletes Scan the Child Table* (https://aicassindra.com/blogs/databases/postgres_unindexed_foreign_key_deletes.html).

`example.py` creates synthetic `orders` and `order_lines` tables (20,000 orders, 400,000 lines, `ON DELETE CASCADE`), deletes 200 orders inside a transaction with `EXPLAIN ANALYZE`, reads the foreign key trigger line and rolls back, with and without an index on `order_lines.order_id`. `--find-only` runs the catalog query that lists foreign keys with no index led by their columns.

## Prerequisites

CPython 3.11 or newer, a scratch PostgreSQL database you can drop tables in (recorded on PostgreSQL 18.4), and `pip install -r requirements.txt` (psycopg 3.3.9 with its binary package). The offline tests need no database.

## Commands

From this directory:

```text
python -m venv .venv && .venv/Scripts/activate      # or: source .venv/bin/activate
pip install -r requirements.txt
set PGDSN=host=localhost port=5432 user=postgres dbname=scratch   # export PGDSN=... on Linux/macOS
python example.py --runs 3
python example.py --find-only
python -m unittest -v test_example.py   # live tests run only when PGDSN is set
```

## Expected output

`recorded-pg18.4.json` holds three runs each from a laptop: the trigger took 16,906 to 20,334 ms over 200 calls without the child index and 11.8 to 24.7 ms with it. Your timings will differ; the shape (one child-table scan per deleted parent without the index) should not.

## Limitations

Single machine, synthetic data, default server settings. The catalog query is conservative: it accepts only an index whose leading columns are exactly the key columns. It drops and recreates two tables, so never point it at a database you care about. All data is synthetic. Views are my own and do not represent any employer, past or present.

## Configuration

`.env.example` documents the settings (none are secrets); the offline parts need none.
