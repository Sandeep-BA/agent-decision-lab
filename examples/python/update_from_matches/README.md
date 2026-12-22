# update_from_matches

**Author: Sandeep Belgavi**

Companion to the guide *An UPDATE With a Join Keeps One of Several Matching Rows* on aicassindra.com
(https://aicassindra.com/blogs/databases/postgres_update_from_multiple_matching_rows.html).

`matches.py` runs an UPDATE with a join whose source has several rows per target, for three physical row orders and several plans, and compares it with a latest-row join, a correlated subquery, MERGE and a scalar subquery. It creates the schema `match_demo` and drops it at the end.

Files: matches.py, test_matches.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer, psycopg 3.2.10 and a disposable PostgreSQL 15 or newer (for MERGE); recorded on PostgreSQL 18.4 on Windows. The script drops and recreates the schema `match_demo`.

## Run

```
python -m pip install -r requirements.txt
export DATABASE_URL=postgresql://postgres@127.0.0.1:5432/postgres
python matches.py
python -m unittest -v
```

## Expected output

```
PostgreSQL 18.4
physical order: oldest first
  nested loop  {'rows': 2, 'values': ['opened', 'opened', None]}
  hash join    {'rows': 2, 'values': ['opened', 'opened', None]}
  merge join   {'rows': 2, 'values': ['opened', 'opened', None]}
physical order: newest first
  nested loop  {'rows': 2, 'values': ['replacement sent', 'opened', None]}
  hash join    {'rows': 2, 'values': ['replacement sent', 'opened', None]}
  merge join   {'rows': 2, 'values': ['replacement sent', 'opened', None]}
physical order: middle first
  nested loop  {'rows': 2, 'values': ['photo received', 'opened', None]}
  hash join    {'rows': 2, 'values': ['photo received', 'opened', None]}
  merge join   {'rows': 2, 'values': ['photo received', 'opened', None]}
oldest first, with an index on (case_id, written_at DESC)
  nested loop, index {'rows': 2, 'values': ['replacement sent', 'opened', None]}
  hash join          {'rows': 2, 'values': ['replacement sent', 'opened', None]}
latest per case      {'rows': 2, 'values': ['replacement sent', 'opened', None]}
correlated, LIMIT 1  {'rows': 3, 'values': ['replacement sent', 'opened', None]}
MERGE                {'error': '21000', 'message': 'MERGE command cannot affect row a second time'}
scalar subquery      {'error': '21000', 'message': 'more than one row returned by a subquery used as an expression'}
pre-check            [(1, 3)]
unique index         23505 Key (case_id)=(1) is duplicated.
```

## Tests

Five tests against the live database: three row orders give three values, the latest-row join gives one, the correlated subquery touches the case without notes, MERGE and the scalar subquery refuse, and the pre-check names the case. All are skipped when no database is reachable.

## Limitations

- Four rows. Which row wins on your tables depends on their layout, plan and version, and that is the point.
- PostgreSQL only.
