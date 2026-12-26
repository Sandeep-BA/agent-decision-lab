# pg_identifier_names

**Author: Sandeep Belgavi**

Companion to the guide *PostgreSQL Cuts Names at 63 Bytes, and IF NOT EXISTS Then Skips Your Index* on aicassindra.com
(https://aicassindra.com/blogs/databases/postgres_identifier_63_byte_truncation.html).

`probe_pg.py` creates indexes, partitions, constraints and column aliases whose names share their first 63 bytes and records results and notices. `names.py` shortens names with a hash of the full name and finds collisions in a list.

All data is synthetic. No secrets are needed; `.env.example` holds no credentials.

Files: names.py, probe_pg.py, measured_pg.json, test_names.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer; names.py needs the standard library only. The probe needs psycopg 3.3.11 and a disposable PostgreSQL cluster (recorded on 18.4). It drops and creates the schema `long_names_probe`.

## Run

```
python names.py
pip install -r requirements.txt
python -m unittest -v
PG_DSN="host=127.0.0.1 port=5432 user=postgres dbname=postgres" python probe_pg.py my_measured_pg.json
PG_DSN="host=127.0.0.1 port=5432 user=postgres dbname=postgres" python -m unittest -v
```

## Expected output

`expected_output.txt` for names.py, `measured_pg.json` for the probe: the second index is skipped with a notice, the December partition is missing, and a drop of constraint v2 removes v1.

## Tests

Six tests: 500 shortened names, the multibyte cut, three readings of the recorded run, and a live comparison when `PG_DSN` is set.

## Limitations

- Measured with a UTF-8 database and the default limit of 63 bytes.
- The hash avoids accidental collisions; it is no protection against deliberate ones.
- The collision check reads a list of names, it does not parse SQL files.
