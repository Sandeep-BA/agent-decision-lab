# postgres_add_column_rewrite

**Author: Sandeep Belgavi**

Companion to the guide *PostgreSQL ADD COLUMN With a Default: Which Forms Rewrite the Table, Measured* on
aicassindra.com (https://aicassindra.com/blogs/databases/postgres_add_column_default_rewrite.html).

- `addcol_probe.py` creates a 1,000,000-row table and runs twelve `ALTER TABLE` forms, detecting a rewrite by a
  changed `pg_relation_filenode()`.
- `addcol_probe2.py` shows the fast-default bookkeeping in `pg_attribute` (`atthasmissing`, `attmissingval`), what a
  later `SET DEFAULT` changes, and the volatility of `now()`, `clock_timestamp()`, `random()` and `gen_random_uuid()`.
- `filenode_check.py` is the CI check from the guide: it applies a migration file statement by statement inside one
  transaction, reports which tables each statement rewrote and how long it ran, then rolls everything back. It exits
  1 if a statement rewrites a table above `--max-mb` without a `-- rewrite-ok` comment.
- `sample_migration.sql` is a synthetic migration for a fictional book store's `orders` table.

Files: addcol_probe.py, addcol_probe2.py, filenode_check.py, sample_migration.sql, test_filenode_check.py,
recorded_addcol_probe.txt, recorded_addcol_probe2.txt, requirements.txt, .env.example.

## Prerequisites

- Python 3.10 or newer and `pip install -r requirements.txt` (psycopg 3.2.10 with its binary package).
- A scratch PostgreSQL 18 database where you may create and drop tables, named by `PGURL` (see `.env.example`).
  Recorded with PostgreSQL 18.4 on Windows 11 and Python 3.13.5.

## Run

```
export PGURL="host=127.0.0.1 port=55416 user=probe dbname=postgres"
python addcol_probe.py
python addcol_probe2.py
python -m unittest -v
python filenode_check.py your_migration.sql --max-mb 100
```

## Expected results

From `recorded_addcol_probe.txt` (single runs on one laptop, so treat times as relative):

| Statement | Rewrite | Time |
| --- | --- | --- |
| ADD COLUMN, no default | no | 6.8 ms |
| ADD COLUMN NOT NULL DEFAULT 0 | no | 21.5 ms |
| ADD COLUMN DEFAULT 'pending' | no | 2.1 ms |
| ADD COLUMN DEFAULT now() | no | 10.6 ms |
| ADD COLUMN DEFAULT clock_timestamp() | yes | 6,062.9 ms |
| ADD COLUMN DEFAULT gen_random_uuid() | yes | 11,322.8 ms |
| ADD COLUMN DEFAULT random() | yes | 6,152.3 ms |
| ADD COLUMN GENERATED ... STORED | yes | 8,960.9 ms |
| ADD COLUMN GENERATED ... VIRTUAL | no | 1.7 ms |
| varchar(20) to varchar(40) | no | 1.4 ms |
| int to bigint | yes | 7,603.8 ms |
| SET NOT NULL | no (scans) | 855.1 ms |

`addcol_probe2.py` prints `atthasmissing` true with `{3}` after the add, old rows still 3 and a new row 5 after
`SET DEFAULT 5`, and `atthasmissing` false after `VACUUM FULL`.

## Tests

Three tests. Two run offline (statement splitting, and the recorded rewrite list). The third runs only when `PGURL`
is set: it creates a 200,000-row `orders` table inside a rolled-back transaction, runs the sample migration through
the checker with a 1 MB threshold and asserts that the uuid default and the type change rewrite the table, that only
the uuid statement fails the check, and that nothing is left behind. All three passed against PostgreSQL 18.4.

## Limitations

- Statements run inside a transaction, so `CREATE INDEX CONCURRENTLY`, `VACUUM` and other statements that cannot run
  in a transaction block will fail the checker; check those separately.
- Statement splitting is line-based: it expects each statement to end with `;` at the end of a line, and does not
  understand dollar-quoted function bodies.
- Times on a copy with less data or a faster disk understate production lock times; scale by table size.
