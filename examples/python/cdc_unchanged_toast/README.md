# cdc_unchanged_toast

**Author: Sandeep Belgavi**

Companion to the guide *PostgreSQL CDC Updates Can Omit Large Unchanged Columns: Unchanged TOAST in Logical Decoding*
on aicassindra.com (https://aicassindra.com/blogs/databases/postgres_logical_decoding_unchanged_toast.html).

- `probe_pg.py`: creates a synthetic Belgavi's Book Store `book_case` table with a 12,000-character `notes` value and a
  9 kB JSON `attachment` (incompressible, so stored out of line), runs three updates under `REPLICA IDENTITY DEFAULT`
  and `FULL`, and prints the `test_decoding` output with long values abbreviated.
- `recorded/test_decoding_pg18.txt`: that output from a local PostgreSQL 18.4 on December 9, 2026.
- `consumer.py`: parses the recorded events and replays them against five consumer rules (write NULL, write a
  placeholder, keep the previous value, fill from the old row, refetch from the source), with and without an initial
  snapshot, and reports which target columns end up wrong.

## Prerequisites

- Python 3.11 or newer. `consumer.py` and the tests use only the standard library.
- To rerun the probe: a disposable PostgreSQL 14 or newer with `wal_level = logical`, a superuser connection, and
  `pip install -r requirements.txt` (psycopg 3.2.10). Set `PG_DSN` as in `.env.example`. The probe drops and creates a
  table named `book_case` and a replication slot named `probe`; never point it at a database you care about.

## Run

```
python consumer.py
python -m unittest -v

# optional, against a disposable database
pip install -r requirements.txt
PG_DSN="host=127.0.0.1 port=5432 user=postgres dbname=scratch" python probe_pg.py
```

| Rule | DEFAULT, with snapshot | DEFAULT, no snapshot | FULL, no snapshot |
| --- | --- | --- | --- |
| Write NULL | notes and attachment wrong | same | same |
| Write placeholder | notes and attachment wrong | same | same |
| Keep previous | correct | attachment missing (4 markers unfilled) | attachment missing |
| Fill from old row | 5 markers unfilled | 5 markers unfilled | correct |
| Refetch | correct, but the first event already sees later notes | correct | correct |

The full matrix is in `expected_output.json`.

## Limitations

- One table, one row, three updates; deletes, key changes and multi-row transactions are not covered.
- The recorded values are abbreviated by the probe, so the replay compares labels, not full values.
- `test_decoding` is a demonstration plugin; `pgoutput` reports the same gap with a `u` marker, and connectors such as
  Debezium map it to their own placeholder. Check what your connector emits.
- Refetch is modelled as reading the final source row; real refetch timing varies.
