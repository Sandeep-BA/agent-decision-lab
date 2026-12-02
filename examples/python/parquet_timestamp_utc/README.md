# Read Parquet Timestamps Correctly by Checking the UTC Adjustment Flag

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Read Parquet Timestamps Correctly by Checking the UTC Adjustment Flag* (https://aicassindra.com/blogs/spark/parquet_timestamp_adjusted_to_utc.html).

`example.py` writes three synthetic book orders placed in Kolkata (23:45 on 30 November, 00:15 and 09:30 on 1 December 2026) to Parquet with pyarrow as a naive wall-clock column, an instant with zone UTC and an instant with zone Asia/Kolkata. It records each column's `isAdjustedToUTC` annotation, the types pyarrow, pandas and DuckDB read back, and the `DATE` of each value under three DuckDB session zones. A second file reproduces a common pipeline mistake: instants converted to UTC digits with the zone dropped. `check_timestamp_columns` and `business_day` are the helpers from the article.

## Prerequisites

CPython 3.11 or newer (recorded with 3.13.5 on Windows x64) and the pinned packages in `requirements.txt`. The `business_day` test runs with the standard library alone; the probe tests skip if the packages are missing.

## Commands

From this directory:

```text
python -m venv .venv
.venv/bin/pip install -r requirements.txt      # Windows: .venv\Scripts\pip
.venv/bin/python example.py                     # print the observations
.venv/bin/python -m unittest -v test_example.py
```

`python example.py --write` refreshes `expected.json`. The full-recording comparison is skipped when your package versions differ from the recorded ones; the per-cell assertions still run.

## Expected output

`placed_local` is written with `isAdjustedToUTC=false`, the other two with `true`; DuckDB reads them as `TIMESTAMP` and `TIMESTAMP WITH TIME ZONE`. The wall-clock date is the same in every session. The instant's date for order 5102 is 30 November in UTC and New York sessions and 1 December in a Kolkata session; order 5103 falls on 30 November in New York. The naive-UTC file shows order 5102 as `2026-11-30 18:45:00` in a Kolkata session, a day earlier than its Kolkata business day, and the annotation check flags that column.

## Limitations

Three rows, one writer (pyarrow) and two readers. Spark, Trino and other engines have their own session and legacy-timestamp settings that are not exercised here. Asia/Kolkata has no daylight saving; zones that do need a rule for repeated and missing hours. All data is synthetic. Views are my own and do not represent any employer, past or present.

## Configuration

`.env.example` documents that the example needs no settings or secrets.
