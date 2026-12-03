# SQLite WAL Keeps Growing While One Reader Stays Open: Checkpoint Starvation, Measured

Author: **Sandeep Belgavi**.

Original teaching example for https://aicassindra.com/blogs/databases/sqlite_wal_growth_long_reader.html.

`example.py` creates a fresh database per scenario in a temporary directory, writes 6,000 small synthetic help-desk commits in WAL mode and reports the size of the `-wal` file: with no reader, with one read transaction held open throughout, with a reader that closes between batches, and two recoveries (`wal_checkpoint(TRUNCATE)` and `journal_size_limit`).

Prerequisites: CPython 3.11 or newer (recorded with 3.13.5 on Windows 11). Standard library only; `requirements.txt` is intentionally empty. `.env.example` documents that nothing is read from the environment. No network, no credentials and no model call.

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

Expected output: `expected.json`, recorded with SQLite 3.49.1 (the build bundled with CPython 3.13.5). The WAL ends at 4.1 MB with no reader and 37.2 MB with one reader held open; a TRUNCATE checkpoint after the reader closes returns it to 0 bytes, and `journal_size_limit` trims it to 1 MB.

Limitations: sizes depend on page size, the SQLite build and the commit pattern; so the tests check relationships (held reader at least twice the no-reader peak, TRUNCATE to zero) rather than exact byte counts. Views are my own and do not represent any employer, past or present.
