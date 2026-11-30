# Reading One Key From a Large jsonb Value Detoasts All of It: TOAST, Compression and Hot Fields

Author: **Sandeep Belgavi**.

Original teaching example for https://aicassindra.com/blogs/databases/postgres_toast_large_jsonb_reads.html.

`run.py` loads 2,000 synthetic order documents of about 25 KB each into two tables, one with pglz and one with lz4 TOAST compression, and measures TOAST size, compression, buffers and time for reading one jsonb key versus a plain column, and TOAST growth after updating one key versus a plain column. `check_result.py` asserts the behaviours the article relies on.

## Prerequisites

PostgreSQL 16 or newer with lz4 support (recorded on 18.4 for Windows), a disposable database, CPython 3.11 or newer and the pinned driver in `requirements.txt`.

## Commands

From this directory:

```text
pip install -r requirements.txt
export DATABASE_URL=postgresql://postgres@127.0.0.1:5432/scratch
python run.py > result.json
python check_result.py result.json
```

## Expected output

`expected-pg18.4-windows.json` is a recorded run: 13,347 buffers for the jsonb key against 15 for the plain column, pglz values stored uncompressed, lz4 values 28 percent smaller, and the TOAST table doubling after a one-key update. Timings vary by machine; sizes and buffer counts should repeat.

## Limitations

One machine, warm cache, timings measured from a Python client including transfer. The script drops and recreates two tables; never point it at a database you care about. All data is synthetic. Views are my own and do not represent any employer, past or present.
