# pg_jsonb_null

**Author: Sandeep Belgavi**

Companion to the guide *One NULL in jsonb_set Erases the Whole PostgreSQL Document* on aicassindra.com
(https://aicassindra.com/blogs/databases/postgres_jsonb_set_null_erases_document.html).

`probe.py` evaluates 14 expressions on one JSON document and runs a bulk update of 1,000 documents from a feed in which 120 values are missing.

All data is synthetic. No secrets are needed; `.env.example` holds no credentials.

Files: probe.py, measured_pg.json, test_measured.py, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer. The probe needs psycopg 3.2.10 and a disposable PostgreSQL database (recorded on 18.4). It drops and creates the schema `jsonb_demo`.

## Run

```
python -m unittest -v
pip install -r requirements.txt
PG_DSN="host=127.0.0.1 port=5432 user=postgres dbname=postgres" python probe.py
PG_DSN="host=127.0.0.1 port=5432 user=postgres dbname=postgres" python -m unittest -v
```

## Expected output

`measured_pg.json`: the plain update reports `UPDATE 1000` and loses 120 documents; the same update on a NOT NULL column fails and loses none.

## Tests

Six tests: five read the recorded run, one repeats it when `PG_DSN` is set.

## Limitations

- Synthetic documents in one session.
- Performance was not measured.
- Other database systems treat NULL in JSON functions differently.
