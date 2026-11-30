# A PostgreSQL LIKE Prefix Search Ignores Its B-tree Index Under a Non-C Collation: text_pattern_ops and COLLATE C

Author: **Sandeep Belgavi**.

Original teaching example, companion to *A PostgreSQL LIKE Prefix Search Ignores Its B-tree Index Under a Non-C Collation: text_pattern_ops and COLLATE C* (https://aicassindra.com/blogs/databases/postgres_like_prefix_collation_index.html).

`probe.py` creates its own schema, loads 200,000 synthetic book titles, and records the top plan node of six queries (LIKE prefix, LIKE with COLLATE "C", the ^@ starts-with operator, ORDER BY with LIMIT, a range, ILIKE) under four index setups, with `enable_seqscan` on and off, then drops the schema. `example.py` turns the recording into the usable-index table.

## Prerequisites

CPython 3.11 or newer. The offline example and tests use the standard library and `recorded_pg18.json`. Re-recording needs PostgreSQL (recorded on 18.4 with an ICU en-US default collation) and `pip install -r requirements-live.txt`; set `LIKE_PROBE_DSN` as in `.env.example`.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
python probe.py > recorded_pg18.json   # optional, needs a disposable PostgreSQL
```

## Expected output

`expected.json`: under en-US the default B-tree serves ORDER BY and ranges but not LIKE or ^@; text_pattern_ops and a COLLATE "C" index serve LIKE and ^@ but not ORDER BY or ranges; only the default index plus text_pattern_ops serves all three; nothing serves ILIKE.

## Limitations

One server version, one collation and one data shape; plan choice between bitmap and plain index scans depends on statistics. All data is synthetic. Views are my own and do not represent any employer, past or present.
