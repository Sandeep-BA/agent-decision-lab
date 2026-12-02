# A CSV Line Is Not a CSV Record: Quoted Newlines Break Line Counts, split -l and Parallel Readers

Author: **Sandeep Belgavi**.

Original teaching example, companion to *A CSV Line Is Not a CSV Record: Quoted Newlines Break Line Counts, split -l and Parallel Readers* (https://aicassindra.com/blogs/spark/csv_quoted_newlines_record_boundaries.html).

`csvsplit.py` writes a synthetic order export for Belgavi's Book Store (20,000 records, seed 20261120, CRLF line ends) in which about 3 percent of notes contain a quoted LF or CRLF, then counts and cuts it four ways: by physical lines (what `wc -l` counts), into pieces of N lines parsed separately (what `split -l` feeds a naive parallel job), into byte ranges where each worker resyncs after the next LF, and into byte ranges cut only at record boundaries found by one quote-parity pass. It also reads the file with Python's `csv` module with and without `newline=''`. `live_probe_duckdb.py` reads the same file with DuckDB.

## Prerequisites

CPython 3.11 or newer. The example and tests use the standard library only. The optional DuckDB probe needs `pip install -r requirements.txt` (duckdb 2.0.1).

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
pip install -r requirements.txt && python live_probe_duckdb.py   # optional
```

## Expected output

`expected.json`: 20,000 records, 589 with a multi-line note, 20,785 physical lines. Pieces of 5,000 and 1,000 lines happen to parse cleanly; pieces of 250 lines give 20,004 rows with 4 malformed (the first is `['Leave with the front desk."']`), pieces of 100 give 22 malformed. Byte ranges resynced at the next LF: 0, 1 and 4 malformed rows for 4, 16 and 64 workers. Byte ranges cut at record boundaries: 20,000 rows and 0 malformed for every worker count. `csv.reader` with `newline=''` keeps the embedded CRLF in 195 notes; without it, 0. `recorded_duckdb_2.0.1.txt`: DuckDB counts 20,000 rows and 589 notes containing LF, with and without parallel reading.

## Limitations

The quote-parity pass assumes RFC 4180 quoting (a quote character only inside quoted fields, doubled); files with backslash escapes or stray quotes need the producer's dialect. One synthetic file; where line cuts land is luck, which is the point. All data is synthetic. Views are my own and do not represent any employer, past or present.
