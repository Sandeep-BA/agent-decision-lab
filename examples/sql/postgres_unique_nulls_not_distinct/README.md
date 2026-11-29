# A PostgreSQL Unique Constraint Lets Duplicate Rows In When a Column Is NULL: NULLS NOT DISTINCT

Author: **Sandeep Belgavi**.

Original teaching example for https://aicassindra.com/blogs/databases/postgres_unique_nulls_not_distinct.html.

`run.py` runs nine scenarios on a synthetic `gift_wrap` table: two NULL vouchers under a plain `UNIQUE (order_id, voucher)`, `ON CONFLICT DO NOTHING` with a NULL key, `UNIQUE NULLS NOT DISTINCT`, `ON CONFLICT DO UPDATE` under it, adding the constraint over existing duplicates and cleaning them first, a partial unique index for the NULL case, a `coalesce()` expression index that conflicts with an empty string, and a catalog query that finds unique indexes over nullable columns. Each scenario rolls back.

## Prerequisites

A disposable PostgreSQL 15 or newer database (recorded on PostgreSQL 18.4), CPython 3.11+ and `pip install -r requirements.txt`.

## Commands

From this directory:

```text
pip install -r requirements.txt
DATABASE_URL=postgresql://postgres@127.0.0.1:55461/postgres python run.py
```

## Expected output

`expected.json` is the recorded output from PostgreSQL 18.4 on a local disposable cluster (0 mismatches on the second run). `run.py --record` rewrites it.

## Limitations

One session and no concurrency. The probe compares SQLSTATE codes and rows, not message text. All data is synthetic. Views are my own and do not represent any employer, past or present.
