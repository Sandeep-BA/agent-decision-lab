# Find Consecutive Runs and Missing Numbers in SQL: the Gaps-and-Islands Technique and Where It Goes Wrong

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Find Consecutive Runs and Missing Numbers in SQL: the Gaps-and-Islands Technique and Where It Goes Wrong* (https://aicassindra.com/blogs/databases/sql_gaps_and_islands_window_functions.html).

`sql.py` holds gaps-and-islands queries for SQLite (and a PostgreSQL form): missing invoice numbers with `LEAD`, and islands of consecutive activity days with four methods (day minus `ROW_NUMBER` over raw rows, day minus `DENSE_RANK`, `ROW_NUMBER` over `DISTINCT` days, and `LAG` start flags with a running `SUM` and an optional tolerance). `model.py` computes the same thing in Python with a brute-force reference; the interactive lab on aicassindra.com runs the same model in the browser.

## Prerequisites

CPython 3.11 or newer. Standard library only; `sqlite3` needs SQLite 3.25 or newer for window functions (the recording used 3.49.1).

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: SQLite and the model agree on every preset; invoices 1001-1003, 1006-1007, 1010-1012 have gaps 1004-1005 and 1008-1009; with repeated days, `ROW_NUMBER` over raw rows finds 9 islands of which 5 are wrong and a longest run of 13 days against a true 5, while `DENSE_RANK` and `DISTINCT` are correct; a one-day tolerance merges 7 islands into 2; bucketing at UTC+05:30 moves 8 of 22 rows to another day (9 islands against 7 by UTC day); without partitioning, two queues give 5 islands instead of 15.

## Limitations

Seeded synthetic events with a fixed UTC offset; real zones with daylight saving need a time zone database. Query performance is not modelled. All data is synthetic. Views are my own and do not represent any employer, past or present.
