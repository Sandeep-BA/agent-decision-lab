# Concurrent ADK Sessions Could Erase Shared user: and app: State: The 5 November Fix and the Test to Keep

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Concurrent ADK Sessions Could Erase Shared user: and app: State: The 5 November Fix and the Test to Keep* (https://aicassindra.com/blogs/adk/adk_python_concurrent_shared_state_lost_writes.html).

`example.py` reproduces the bug class without ADK: four writers add their own `user:` key to one shared JSON row by read, merge and write back, and the result is compared with a per-scope `asyncio.Lock` and a single-statement `json_patch` merge. `live_probe.py` ran four concurrent sessions of one user through ADK's `DatabaseSessionService`; the `recorded_*.json` files hold 20 trials each for the parent commit 245f5d5 and the fix 6b2d455, in-memory and file-backed SQLite, with and without an injected 50 ms delay after each state-row read.

## Prerequisites

CPython 3.11 or newer for the offline example (standard library sqlite3 with JSON support). The live probe needs google-adk built from the two commits named below, SQLAlchemy 2.1.8 and aiosqlite 0.22.1 (`requirements-live.txt`; the exact recorded environments are in `requirements-live-parent.lock.txt` and `requirements-live-fix.lock.txt`).

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
python live_probe.py :memory: parent   # optional, inside a venv with ADK at the chosen commit
```

## Expected output

`expected.json`: read-merge-write keeps 1 of 4 keys; the lock and the single statement keep 4. Recorded ADK runs: the parent with `:memory:` kept 20 of 80 `user:` keys (0 of 20 trials complete); the fix kept 80; file-backed SQLite kept 80 on both, because the parent already began read-write transactions with BEGIN IMMEDIATE there.

## Limitations

SQLite only, builds from Git rather than a release, one Windows machine. PostgreSQL, MySQL and Redis were not run. No model is called. All data is synthetic. Views are my own and do not represent any employer, past or present.
