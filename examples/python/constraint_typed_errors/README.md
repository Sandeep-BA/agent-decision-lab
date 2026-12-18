# constraint_typed_errors

**Author: Sandeep Belgavi**

Companion to the guide *Let the Database Refuse an Agent Write: Constraint Names Become Typed Tool Errors* on aicassindra.com
(https://aicassindra.com/blogs/system_design/agent_write_constraint_violations_typed_errors.html).

`return_store.py` declares the invariants of Belgavi's Book Store returns in SQLite (CHECK constraints, a partial unique index, two BEFORE INSERT triggers and a foreign key) and wraps the insert in a write tool that maps every violation to a stable error code, a retryable flag and a hint for the agent. A scripted sequence of seven agent proposals shows each code.

Files: return_store.py, test_return_store.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer; recorded with Python 3.13 on Windows 11. Standard library only (sqlite3; recorded with SQLite 3.49.1). No model is called.

## Run

```
python return_store.py
python return_store.py --json
python -m unittest -v
```

## Expected output

```
sqlite 3.49.1
valid return of 1 of 3                 -> CREATED                  retryable=-
second open return on the same line    -> OPEN_RETURN_EXISTS       retryable=False
more copies than ordered on L-2        -> RETURN_EXCEEDS_ORDERED   retryable=False
refund above what was paid for L-2     -> REFUND_EXCEEDS_PAID      retryable=False
zero copies                            -> RETURN_QTY_NOT_POSITIVE  retryable=False
line that does not exist               -> UNKNOWN_ORDER_LINE       retryable=False
valid return of 1 of 2 on L-2          -> CREATED                  retryable=-
rows stored                            -> R-1,R-7                  retryable=-
```

## Tests

Seven tests: the scripted codes, refused writes leave no rows, SQLite names the columns of a failed unique index rather than the index, a closed return frees the line, cumulative quantity and refund limits, a locked database maps to the retryable STORE_BUSY code, and an unknown error stops instead of retrying.

## Limitations

- SQLite error text is the only source of the constraint name; PostgreSQL exposes it as a structured field (constraint_name), which is safer to match.
- When one row breaks several rules the database reports one of them; the contract must not assume it is the only problem.
- The schema is a teaching fixture, not a returns system.
