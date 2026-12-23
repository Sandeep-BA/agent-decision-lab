# column_length_contract

**Author: Sandeep Belgavi**

Companion to the guide *When Agent Text Meets a Legacy Column Length Limit* on aicassindra.com
(https://aicassindra.com/blogs/system_design/agent_text_legacy_column_length_limits.html).

`lengths.py` sends five agent-written case summaries through four write paths into a `varchar(60)` column: PostgreSQL with a bound parameter, PostgreSQL with an explicit `::varchar(60)` cast, SQLite with the same DDL, and a JSON Schema check (`maxLength` 60) at the tool boundary. `save_summary` is the tool the agent should call instead: it checks the limit in characters before any SQL and returns a typed error the agent can act on, and the table carries a CHECK for other writers.

Files: lengths.py, test_lengths.py, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer with jsonschema 4.25.1; psycopg 3.2.10 and a disposable PostgreSQL for the PostgreSQL columns (recorded on PostgreSQL 18.4 on Windows 11). The script drops and recreates the table `case_note`.

## Run

```
python -m pip install -r requirements.txt
python lengths.py
export DATABASE_URL=postgresql://postgres@127.0.0.1:5432/postgres
python lengths.py
python -m unittest -v
```

## Expected output

```
short              {'chars': 50, 'utf8_bytes': 50, 'tool schema': 'accepted', 'sqlite': 'stored 50 chars', 'postgres bound parameter': 'stored 50 chars', 'postgres explicit cast': 'stored 50 chars'}
long               {'chars': 107, 'utf8_bytes': 107, 'tool schema': 'rejected: maxLength 60', 'sqlite': 'stored 107 chars', 'postgres bound parameter': 'error 22001', 'postgres explicit cast': 'stored 60 chars, cut'}
trailing spaces    {'chars': 78, 'utf8_bytes': 78, 'tool schema': 'rejected: maxLength 60', 'sqlite': 'stored 78 chars', 'postgres bound parameter': 'stored 60 chars, cut', 'postgres explicit cast': 'stored 60 chars, cut'}
accented           {'chars': 58, 'utf8_bytes': 61, 'tool schema': 'accepted', 'sqlite': 'stored 58 chars', 'postgres bound parameter': 'stored 58 chars', 'postgres explicit cast': 'stored 58 chars'}
kannada script     {'chars': 48, 'utf8_bytes': 116, 'tool schema': 'accepted', 'sqlite': 'stored 48 chars', 'postgres bound parameter': 'stored 48 chars', 'postgres explicit cast': 'stored 48 chars'}
typed tool, long            {'ok': False, 'error': 'too_long', 'field': 'summary', 'limit': 60, 'length': 107, 'unit': 'characters'}
typed tool, trailing spaces {'ok': False, 'error': 'too_long', 'field': 'summary', 'limit': 60, 'length': 78, 'unit': 'characters'}
typed tool, kannada script  {'ok': True, 'stored': 48}
```

## Tests

Eight tests: lengths in characters and bytes, the schema check, SQLite storing 107 characters in `VARCHAR(60)`, the typed error and the retry, the CHECK constraint, and three PostgreSQL tests (error 22001 on the bound parameter, silent cut with the explicit cast, trailing spaces cut without an error, multibyte text fitting by characters). The PostgreSQL tests are skipped without `DATABASE_URL`.

## Limitations

- PostgreSQL and SQLite only. Other databases count length in other units (bytes, UTF-16 code units) and behave differently; measure yours.
- Lengths are counted in code points, as PostgreSQL and JSON Schema do. A user sees graphemes, which can differ for combining marks and emoji.
- No model is called; the summaries are fixed strings.
