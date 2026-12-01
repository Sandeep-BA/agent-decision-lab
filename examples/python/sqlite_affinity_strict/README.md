# Use SQLite STRICT Tables to Catch Unexpected Column Types

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Use SQLite STRICT Tables to Catch Unexpected Column Types* (https://aicassindra.com/blogs/databases/sqlite_type_affinity_strict_tables.html).

`example.py` inserts typed and untyped values into a normal SQLite table and into a STRICT table and records what was stored, how comparisons, sums and ordering behave with mixed types, and which inserts STRICT rejects.

## Prerequisites

CPython 3.11 or newer with its bundled `sqlite3` (recorded with SQLite 3.49.1 in CPython 3.13.5). STRICT tests need SQLite 3.37.0 or newer.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected-sqlite-3.49.1.json`. Highlights: the INTEGER column keeps the text `two`; `'01003'` becomes 1003; `sum(qty)` is 9.5; `2 = '2'` is 0 without a column; STRICT rejects `'two'` and 4.5 but stores `'1001'` as an integer.

## Limitations

In-memory database, four rows. Other SQLite builds may differ in edge cases such as whitespace handling, which the article labels as measured rather than documented. All data is synthetic. Views are my own and do not represent any employer, past or present.

## Configuration

The accompanying `.env.example` documents optional settings. Offline tests need no secrets.
