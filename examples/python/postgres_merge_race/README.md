# PostgreSQL MERGE Is Not a Concurrency-Safe Upsert: Unique Violations Under Concurrent Inserts

Author: **Sandeep Belgavi**.

Companion article: https://aicassindra.com/blogs/databases/postgres_merge_concurrent_insert_unique_violation.html

`race.py` holds one transaction open with an uncommitted insert of a new ISBN, runs the same statement for the same ISBN from a second connection, commits the first and records what the second did, for `MERGE` and `INSERT ... ON CONFLICT DO UPDATE` at Read Committed and Repeatable Read. `retry.py` is the retry-on-23505 wrapper from the article, tested offline with a fake connection.

## Prerequisites

Python 3.11 or later and `psycopg[binary]==3.2.10` (pinned). `race.py` needs a disposable PostgreSQL 15 or later server; it drops and creates a table named `book_stock`.

## Commands

```text
python -m pip install -r requirements.txt
python -m unittest discover -v
PG_DSN="host=127.0.0.1 port=5432 dbname=scratch user=scratch" python race.py
```

The `.env.example` file is a template only and is not loaded automatically. No credentials are required.

## Fixtures and expected output

Recorded on December 6, 2026 against PostgreSQL 18.4 in `recorded-output.json`: MERGE at Read Committed and Repeatable Read fails in the second session with 23505 and the final quantity is 3; ON CONFLICT at Read Committed commits and the final quantity is 5; ON CONFLICT at Repeatable Read fails with 40001 and the final quantity is 3. The offline tests do not need a server.

## Limitations

Never point `PG_DSN` at a database you care about. One key, two sessions, one timing; it demonstrates documented behaviour, it is not a load test.

Views are my own and do not represent any employer, past or present.
