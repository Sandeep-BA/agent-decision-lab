# PostgreSQL statement_timeout, idle_in_transaction_session_timeout and transaction_timeout: What Each Ends and What the Client Sees

Author: **Sandeep Belgavi**.

Original teaching example, companion to *PostgreSQL statement_timeout, idle_in_transaction_session_timeout and transaction_timeout: What Each Ends and What the Client Sees* (https://aicassindra.com/blogs/databases/postgres_statement_idle_transaction_timeouts.html).

`live_probe.py` creates a throwaway PostgreSQL cluster with `initdb` (trust authentication on 127.0.0.1, no password), runs eight checks with psycopg and prints JSON: `statement_timeout` in autocommit and inside `BEGIN`, `idle_in_transaction_session_timeout` while holding a row lock that another writer waits on, `transaction_timeout` across short statements and on one autocommit statement, both timeouts together, `idle_session_timeout`, and a role-level default. `timeouts.py` is a small model of which timeout fires first for a transaction made of statements and idle gaps; `example.py` applies it to an agent tool at Belgavi's Book Store that opens a transaction, then waits 4 s for a model before writing.

## Prerequisites

CPython 3.11 or newer. `timeouts.py`, `example.py` and the tests use the standard library and the recording only. The optional live probe needs PostgreSQL 17 or newer binaries (`initdb`, `pg_ctl`) in `PG_BIN` and `pip install -r requirements.txt` (psycopg 3.3.9). The recording was made with PostgreSQL 18.4 on Windows 11.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
PG_BIN=/path/to/pg/bin python live_probe.py > recorded.json   # optional; PG_PORT defaults to 55431
```

## Expected output

`recorded_pg18.4.json`: `statement_timeout` raised `QueryCanceled` 57014 after 0.5 s and the session stayed usable; inside `BEGIN` the next statement failed with 25P02 until `ROLLBACK`. `idle_in_transaction_session_timeout` closed the connection (the client saw `OperationalError ... server closed the connection unexpectedly` on its next call), the blocked writer went through and quantity ended at 15. `transaction_timeout` raised `TransactionTimeout` 25P04 and closed the connection after 3 statements of 0.3 s, also on one 3 s autocommit statement, and before a longer `statement_timeout`. `idle_session_timeout` closed the session. A role default of 1500ms applied to new sessions, which could still `SET` it to 10min. `expected.json`: `statement_timeout` alone never stops the agent's 4 s idle gap; the other two do.

## Limitations

Single machine, one client library; drivers word the closed-connection error differently. The model ignores lock_timeout, network latency and server-side cancellation delay. All data is synthetic. Views are my own and do not represent any employer, past or present.
