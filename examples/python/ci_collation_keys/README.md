# ci_collation_keys

**Author: Sandeep Belgavi**

Companion to the guide *Case-Insensitive Keys in PostgreSQL: Nondeterministic Collations* on aicassindra.com
(https://aicassindra.com/blogs/databases/postgres_nondeterministic_collation_case_insensitive_keys.html).

`keys.py` creates a schema `ci_demo` and tries five pairs of spellings against plain text, a unique index on `lower()`, `citext`, and two nondeterministic ICU collations. It also shows a case-sensitive session key under a case-insensitive collation, DISTINCT, LIKE and the plans on 50,000 rows, and drops the schema at the end.

Files: keys.py, test_keys.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer, psycopg 3.2.10 and a disposable PostgreSQL 16 or newer with ICU (18 for the LIKE row); recorded on PostgreSQL 18.4 on Windows. The script drops and recreates the schema `ci_demo`.

## Run

```
python -m pip install -r requirements.txt
export DATABASE_URL=postgresql://postgres@127.0.0.1:54321/postgres
python keys.py
python -m unittest -v
```

## Expected output

```
PostgreSQL 18.4
second spelling         login_exact   login_lower   login_ci      login_ci_ai   login_citext  
case                    both kept     duplicate     duplicate     duplicate     duplicate     
accent                  both kept     both kept     both kept     duplicate     both kept     
composed vs decomposed  both kept     both kept     duplicate     duplicate     both kept     
sharp s                 both kept     both kept     both kept     duplicate     both kept     
trailing space          both kept     both kept     both kept     both kept     both kept     
session 'sess-aB12' finds owner of 'sess-Ab12': Geetha
DISTINCT over Returns/RETURNS/returns: ['Returns'] group size 3
LIKE under the collation: True
plan, equality: Index Only Scan using login_ci_pkey on login_ci   Index Cond: (email = 'READER77@EXAMPLE.ORG'::text)
plan, LIKE prefix: Seq Scan on login_ci   Filter: (email ~~ 'READER77%'::text)
```

## Tests

Five tests against the live database: the uniqueness table, the merged session key, DISTINCT keeping one spelling, the plans, and LIKE on PostgreSQL 18. All are skipped when no database is reachable.

## Limitations

- Plans come from 50,000 rows on one machine.
- ICU rules depend on the ICU version that the server was built with.
- The citext row is skipped if the extension is not available.
