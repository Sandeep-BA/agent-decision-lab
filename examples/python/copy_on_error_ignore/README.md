# copy_on_error_ignore

**Author: Sandeep Belgavi**

Companion to the guide *PostgreSQL COPY ON_ERROR ignore: What It Skips and What Still Fails* on aicassindra.com
(https://aicassindra.com/blogs/databases/postgres_copy_on_error_ignore.html).

`precheck.py` predicts, line by line, what PostgreSQL 18 `COPY ... (FORMAT csv, ON_ERROR ignore)` does with a CSV file for the `orders_in` table: load, skip (type conversion failures) or abort the whole load (framing errors, NOT NULL, CHECK and duplicate keys), and splits the file into lines for COPY and quarantined lines. `probe_pg.py` measures the real behaviour; `pg_measured.json` is its output on PostgreSQL 18.4.

All data is synthetic (Belgavi's Book Store). No secrets are needed: `.env.example` is empty on purpose.

Files: precheck.py, probe_pg.py, pg_measured.json, test_precheck.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer, standard library only; recorded with Python 3.13.5 on Windows 11. Only `probe_pg.py` needs psycopg 3.2.10 (requirements.txt) and a scratch PostgreSQL 18 server.

## Run

```
python precheck.py
python precheck.py my_file.csv --json
python -m unittest -v
pip install -r requirements.txt
python probe_pg.py "postgresql://user@localhost:5432/scratch" > pg_measured.json
```

## Expected output

```
line  1  load   
line  2  skip   not an integer in column "quantity"
line  3  skip   invalid date in column "ordered"
line  4  skip   too long for varchar(12) in column "title"
line  5  abort  extra data after last expected column
line  6  abort  missing data for column "title"
line  7  abort  null value in column "customer" violates not-null constraint
line  8  abort  violates check constraint orders_in_quantity_check
line  9  abort  duplicate key value violates unique constraint orders_in_pkey
line 10  abort  unterminated CSV quoted field
line 11  load   
5 lines go to COPY, 6 quarantined
```

## Tests

Eight tests: every measured bad row against the prediction, stop versus ignore, REJECT_LIMIT and LOG_VERBOSITY silent, the pre-check followed by COPY (6 quarantined, 2 loaded, 3 skipped), the sample split, quoted empty versus NULL, existing keys, and conversion errors taking precedence over constraints.

## Limitations

- The pre-check encodes the rules of one table; adapt COLUMNS and the checks to your schema and keep the database test.
- Embedded newlines in quoted CSV fields are not handled; the sample has none.
- probe_pg.py drops and re-creates table orders_in.
