# hive_partition_types

**Author: Sandeep Belgavi**

Companion to the guide *DuckDB Reads Hive Partition Values as Typed Columns: Leading Zeros, Dates and hive_types* on aicassindra.com
(https://aicassindra.com/blogs/spark/duckdb_hive_partition_type_inference.html).

`hive_probe.py` and `hive_probe2.py` write small synthetic Parquet datasets for a book store's orders
under `store=` and `day=` directories and record how DuckDB types the partition values, with and without
`hive_types`; their results with DuckDB 2.0.1 are in `recorded_hive_probe.json` and `recorded_hive_probe2.json`.
`partition_check.py` is a writer-side validator that flags non-conforming directory names, plus a helper that
returns the pinned-type SQL.

Files: hive_probe.py, hive_probe2.py, partition_check.py, test_partition_check.py, recorded_hive_probe.json, recorded_hive_probe2.json, expected_output.txt, requirements.txt, .env.example, .gitignore.

## Prerequisites

Python 3.10 or newer; recorded with Python 3.13.5 on Windows 11 and duckdb 2.0.1 (pinned in requirements.txt). `partition_check.py` alone needs only the standard library.

## Run

```
python -m venv .venv
.venv\Scripts\activate   (Windows; on Linux or macOS: source .venv/bin/activate)
pip install -r requirements.txt
python partition_check.py
python hive_probe.py
python hive_probe2.py
python -m unittest -v
```

## Expected output

`partition_check.py` flags `store=7`, `store=10`, `store=K12` and `day=2026-12-2`, then prints:

```
SELECT * FROM read_parquet('lake/orders/**/*.parquet', hive_partitioning = true, hive_types = {'store': VARCHAR, 'day': DATE})
```

## Tests

Five tests, all passing with duckdb 2.0.1: non-conforming directories are flagged, the SQL pins types, the inferred type flips when a padded code appears, an integer filter merges codes that differ only by leading zeros, and a pinned VARCHAR column is stable.

## Limitations

- The probes write `data/` and `data2/` next to the scripts (ignored by git); delete them freely.
- Inference behaviour is recorded for DuckDB 2.0.1 only. Re-run the probes after upgrading.
- The validator rules (three-digit store codes, ISO dates) are examples; encode your own layout.
