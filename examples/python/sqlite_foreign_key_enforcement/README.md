# SQLite Ignores Your Foreign Keys Until Each Connection Turns Them On

Author: **Sandeep Belgavi**.

Original teaching example, companion to *SQLite Ignores Your Foreign Keys Until Each Connection Turns Them On* (https://aicassindra.com/blogs/databases/sqlite_foreign_keys_enforcement_pragma.html).

`fk.py` measures SQLite foreign key enforcement: a default connection, an enabled one, the pragma inside a transaction, Python's `autocommit=False`, two connections to one file, existing orphans found with `PRAGMA foreign_key_check`, and a deferred constraint checked at commit.

## Prerequisites

CPython 3.12 or newer (for `autocommit`). Standard library only; results depend on the SQLite build (the recording used SQLite 3.49.1 bundled with CPython 3.13.5).

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: a default connection reads 0, accepts an orphan and does not cascade; an enabled one rejects the orphan and cascades; the pragma inside a transaction and on an `autocommit=False` connection is ignored; a second connection to the same file is not enforced; enabling keeps 4 rows and `foreign_key_check` reports rowids 2, 3 and 4; a deferred child before its parent commits, a deferred orphan fails at commit and leaves the transaction open.

## Limitations

One SQLite build. Builds compiled with `SQLITE_OMIT_FOREIGN_KEY` return no row for the pragma. All data is synthetic. Views are my own and do not represent any employer, past or present.
