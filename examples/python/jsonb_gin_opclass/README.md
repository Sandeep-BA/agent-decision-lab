# jsonb_ops or jsonb_path_ops: Which GIN Index Your jsonb Query Can Use

Author: **Sandeep Belgavi**.

Companion article: https://aicassindra.com/blogs/databases/postgres_jsonb_gin_ops_vs_path_ops.html

Builds two small synthetic tables of help-desk cases, indexed with jsonb_ops and jsonb_path_ops plus an expression B-tree, and asks EXPLAIN (with sequential scans disabled) which index can serve each query shape.

## Prerequisites

Python 3.11 or later. The recorded tests need no packages; live runs need `psycopg[binary]==3.2.10` (see `requirements.txt`) and a PostgreSQL 18 server you can create scratch tables in.

## Commands

```text
python demo.py
python demo.py --live "host=127.0.0.1 port=5432 user=me dbname=scratch"
OPCLASS_DSN="..." python -m unittest discover -v
python -m unittest discover -v
```

The `.env.example` file is a template only and is not loaded automatically. No credentials are required.

## Fixtures and expected output

All data is synthetic (Belgavi's Book Store help-desk cases and services). Containment and jsonpath use either GIN index; key existence (`?`) only jsonb_ops; `->>` equality neither GIN index, only the expression B-tree. `recorded-plans.json` was produced by a live run against PostgreSQL 18.4 on December 7, 2026, and the live test passed against the same server. `recorded-output.json` is the output of `python demo.py` on December 7, 2026.

## Limitations

Answers "can this index serve the operator", not "will the planner choose it" on your data; check real plans with EXPLAIN ANALYZE. The live mode creates and drops tables named opc_ops and opc_path.

Views are my own and do not represent any employer, past or present.
