"""The gaps-and-islands queries, run in SQLite (window functions need SQLite 3.25 or newer).

Author: Sandeep Belgavi. Synthetic data only.
The same statements run on PostgreSQL with the date arithmetic shown in POSTGRES below.
"""
import sqlite3

ISLANDS = {
    'row_number': """
        WITH k AS (
          SELECT queue, day, day - ROW_NUMBER() OVER (PARTITION BY grp ORDER BY day, ts, queue) AS key, grp
          FROM activity)
        SELECT grp, MIN(day) AS start_day, MAX(day) AS end_day, COUNT(DISTINCT day) AS active_days, COUNT(*) AS n
        FROM k GROUP BY grp, key ORDER BY grp, start_day, end_day, active_days, n""",
    'dense_rank': """
        WITH k AS (
          SELECT queue, day, day - DENSE_RANK() OVER (PARTITION BY grp ORDER BY day) AS key, grp
          FROM activity)
        SELECT grp, MIN(day) AS start_day, MAX(day) AS end_day, COUNT(DISTINCT day) AS active_days, COUNT(*) AS n
        FROM k GROUP BY grp, key ORDER BY grp, start_day, end_day, active_days, n""",
    'distinct': """
        WITH d AS (SELECT DISTINCT grp, day FROM activity),
             k AS (SELECT grp, day, day - ROW_NUMBER() OVER (PARTITION BY grp ORDER BY day) AS key FROM d)
        SELECT k.grp, MIN(k.day) AS start_day, MAX(k.day) AS end_day, COUNT(DISTINCT k.day) AS active_days, COUNT(*) AS n
        FROM k JOIN activity a ON a.grp = k.grp AND a.day = k.day
        GROUP BY k.grp, k.key ORDER BY k.grp, start_day, end_day, active_days, n""",
    'lag': """
        WITH f AS (
          SELECT grp, day, ts, queue,
                 CASE WHEN LAG(day) OVER w IS NULL OR day - LAG(day) OVER w > 1 + :tolerance THEN 1 ELSE 0 END AS starts
          FROM activity WINDOW w AS (PARTITION BY grp ORDER BY day, ts, queue)),
             k AS (SELECT grp, day, SUM(starts) OVER (PARTITION BY grp ORDER BY day, ts, queue
                                                     ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS key FROM f)
        SELECT grp, MIN(day) AS start_day, MAX(day) AS end_day, COUNT(DISTINCT day) AS active_days, COUNT(*) AS n
        FROM k GROUP BY grp, key ORDER BY grp, start_day, end_day, active_days, n""",
}

# Missing invoice numbers: each gap is the space between a number and the next one present.
GAPS = """
    SELECT invoice_no + 1 AS first_missing, next_no - 1 AS last_missing
    FROM (SELECT invoice_no, LEAD(invoice_no) OVER (ORDER BY invoice_no) AS next_no FROM invoices)
    WHERE next_no - invoice_no > 1 ORDER BY first_missing"""

POSTGRES = """
-- PostgreSQL: the activity day of a timestamptz in one fixed zone, then the dense-rank key.
WITH a AS (
  SELECT queue, (created_at AT TIME ZONE 'Asia/Kolkata')::date AS day FROM case_events),
k AS (
  SELECT queue, day, day - (DENSE_RANK() OVER (PARTITION BY queue ORDER BY day))::int AS key FROM a)
SELECT queue, MIN(day) AS start_day, MAX(day) AS end_day, COUNT(DISTINCT day) AS active_days
FROM k GROUP BY queue, key ORDER BY queue, start_day;
"""


def islands(rows, method, tolerance=0, partition='yes'):
    """rows: (queue, ts, day). Returns (group, start_day, end_day, active_days, rows) tuples from SQLite."""
    con = sqlite3.connect(':memory:')
    con.execute('CREATE TABLE activity (queue TEXT, ts INTEGER, day INTEGER, grp TEXT)')
    con.executemany('INSERT INTO activity VALUES (?, ?, ?, ?)', [(q, ts, d, q if partition == 'yes' else '*') for q, ts, d in rows])
    out = con.execute(ISLANDS[method], {'tolerance': tolerance} if method == 'lag' else {}).fetchall()
    con.close()
    return out


def missing_numbers(numbers):
    con = sqlite3.connect(':memory:')
    con.execute('CREATE TABLE invoices (invoice_no INTEGER PRIMARY KEY)')
    con.executemany('INSERT INTO invoices VALUES (?)', [(n,) for n in numbers])
    out = con.execute(GAPS).fetchall()
    con.close()
    return out


def sqlite_version():
    return sqlite3.sqlite_version
