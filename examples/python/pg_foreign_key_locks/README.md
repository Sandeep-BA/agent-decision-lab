# pg_foreign_key_locks

**Author: Sandeep Belgavi**

Companion to the guide *Which Parent Updates Block Child Inserts in PostgreSQL? Foreign Key Row Locks* on aicassindra.com
(https://aicassindra.com/blogs/databases/postgres_foreign_key_row_locks_key_share.html).

`fk_locks.py` opens two sessions. One runs an operation on a parent row and stays open; the other inserts a child row under a 400 ms `lock_timeout`, and then the order is reversed. It also runs two writers that each insert a child and then lock the parent.

Files: fk_locks.py, test_fk_locks.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer, psycopg 3.2.10 and a disposable PostgreSQL database; recorded on PostgreSQL 18.4. The script drops and recreates the schema `fk_lab`.

## Run

```
python -m pip install -r requirements.txt
export DATABASE_URL="dbname=fk_lab_db host=127.0.0.1"
python fk_locks.py
python -m unittest -v
```

## Expected output

```
18.4
parent operation                      child insert waits   waits for child insert
update status                                         no                       no
update id to the same value                           no                       no
update unique code to a new value                    yes                      yes
update id to a new value                             yes                      yes
delete                                               yes                      yes
select for key share                                  no                       no
select for share                                      no                       no
select for no key update                              no                       no
select for update                                    yes                      yes
both insert a child, then SELECT FOR UPDATE the parent: ['committed', 'deadlock']
both insert a child, then SELECT FOR NO KEY UPDATE:    ['committed', 'committed']
both insert a child, then UPDATE a counter:            ['committed', 'committed']
```

## Tests

Two tests against the live database: the full wait matrix in both directions, and the deadlock with SELECT FOR UPDATE that disappears with FOR NO KEY UPDATE or a plain counter update.

## Limitations

- A wait is detected as a 400 ms lock timeout, so a very slow server could report a false wait.
- READ COMMITTED isolation only.
- One parent row and one foreign key; multixact cost is not measured.
