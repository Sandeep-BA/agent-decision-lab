# PostgreSQL timestamp Versus timestamptz: What Each Stores, How the Session TimeZone Changes Reads, and the Hour That Repeats

Author: **Sandeep Belgavi**.

Original teaching example, companion to *PostgreSQL timestamp Versus timestamptz: What Each Stores, How the Session TimeZone Changes Reads, and the Hour That Repeats* (https://aicassindra.com/blogs/databases/postgres_timestamp_vs_timestamptz.html).

`probe.py` creates one table on a scratch PostgreSQL database, writes synthetic Belgavi's Book Store order times as both `timestamp` and `timestamptz`, and reads them back under different session `TimeZone` settings: rendering, epoch, casts, comparisons, `AT TIME ZONE`, POSIX offset strings, the London daylight-saving gap and overlap, and orders per day. `recorded-postgresql-18.4.json` is its output on PostgreSQL 18.4.

## Prerequisites

CPython 3.11 or newer. The recorded tests need only the standard library. Rerunning the probe needs PostgreSQL (recorded on 18.4) and `psycopg` from `requirements-probe.txt`. No credentials are needed; `.env.example` lists the only optional setting, if any.

## Commands

From this directory:

```text
python -m unittest -v test_example.py
python -m pip install -r requirements-probe.txt
PG_DSN="host=127.0.0.1 port=5432 dbname=scratch user=postgres" python probe.py
PG_DSN="..." python -m unittest -v test_example.py   # also reruns the probe and compares
```

## Expected output

From the recording: the same `timestamptz` row renders as 09:30+05:30 in Asia/Kolkata, 04:00+00 in Europe/London and 23:00-05 the previous day in America/New_York, with one epoch (1795060800); the `timestamp` row reads 09:30:00 everywhere and silently ignores an offset in its literal. Casting `timestamp` to `timestamptz` differs by 5.5 hours between sessions. The string zone `+05:30` is a POSIX offset and gives 22:30 the previous day. On 25 October 2026 in London 01:30 occurs twice, the day lasts 25 hours, and `+ 1 day` and `+ 24 hours` differ by an hour. Orders per day depend on the zone the query groups in.

## Limitations

One server version, one table, fixed zones. Time zone rules come from the server's tz database, so a server with older rules can differ around changed transitions. All data is synthetic. Views are my own and do not represent any employer, past or present.
