# lost_commit_reply

**Author: Sandeep Belgavi**

Companion to the guide *A Lost COMMIT Reply Makes a Safe-Looking Retry Write Twice* on aicassindra.com
(https://aicassindra.com/blogs/distributed/postgres_lost_commit_reply_retry_pg_xact_status.html).

`lost_commit.py` puts a small TCP proxy between psycopg and PostgreSQL and cuts one connection around COMMIT in three ways. It runs a plain retry, a retry with a unique request id, and a retry that asks `pg_xact_status` first, and counts the rows.

Files: lost_commit.py, test_lost_commit.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer, psycopg 3.2.10 and a disposable PostgreSQL database that accepts unencrypted loopback connections; recorded on PostgreSQL 18.4. The script drops and recreates the schema `refund_lab`.

## Run

```
python -m pip install -r requirements.txt
export DATABASE_URL="host=127.0.0.1 port=5432 user=postgres dbname=lab"
python lost_commit.py
python -m unittest -v
```

## Expected output

```
PostgreSQL 18.4 psycopg 3.2.10
naive           before  rows 1  ok
naive           reply   rows 2  ok
naive           slow    rows 1  ok
with_request_id before  rows 1  ok, new row
with_request_id reply   rows 1  ok, row was already there
with_request_id slow    rows 1  ok, new row
with_status     before  rows 1  ok after aborted
with_status     reply   rows 1  ok, server says committed
with_status     slow    rows 1  ok after in progress then aborted
one status call, server slow to notice: first answer: in progress
```

## Tests

Four tests against the live database: the plain retry writes twice only when the reply is lost, both repairs write once in all three modes, and a single status question can be answered with in progress.

## Limitations

- The proxy closes sockets; a silent network needs timeouts as well.
- One server. After a failover the status question must reach a server that has the transaction.
- READ COMMITTED isolation only.
