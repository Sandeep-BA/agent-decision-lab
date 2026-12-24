# pgbouncer_1_26_2_audit

**Author: Sandeep Belgavi**

Companion to the guide *PgBouncer 1.26.2: Which Configurations Its Ten Fixes Affect* on aicassindra.com
(https://aicassindra.com/blogs/security/pgbouncer_1_26_2_auth_query_pool_fixes.html).

`audit.py` reads PgBouncer configuration directories (`meta.json` with the version and `auth_file` users, `pgbouncer.ini`, optional `hba.conf`) and reports which of the ten PgBouncer 1.26.2 security fixes describe that configuration, with the reason. Four synthetic Belgavi's Book Store pools are in `fixtures/`. The fixtures hold no password material: `auth_file` entries are generated as set or empty.

All data is synthetic (Belgavi's Book Store). No secrets are needed: `.env.example` is empty on purpose.

Files: audit.py, fixtures/, test_audit.py, expected_output.txt, .env.example.

## Prerequisites

Python 3.10 or newer, standard library only; recorded with Python 3.13.5 on Windows 11. Nothing is installed and nothing connects to PgBouncer or PostgreSQL.

## Run

```
python audit.py
python audit.py path/to/configs
python -m unittest -v
```

## Expected output

```
desk_session (1.26.1): 145684, 145685
orders_transaction (1.26.0): 145678, 145680, 145681, 145683, 145684, 145685, 145687
reports_hba (1.25.1): 145679, 145681, 145684, 145685, 145686, 145687
upgraded (1.26.2): none
```

## Tests

Eight tests: the four fixtures, version ranges, per-database pool modes, auth_query methods, empty SCRAM passwords, HBA parsing with LDAP and clear-text methods, the prepared statement default and the fixed version.

## Limitations

- A triage aid built from one reading of the 1.26.2 changelog; it does not prove a deployment safe, and upgrading fixes all ten.
- It cannot see roles with expired passwords (pg_authid), vendor backports or who can reach the port.
- No PgBouncer binary was run to produce it.
