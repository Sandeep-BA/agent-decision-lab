# Record Who Acted: Agent, Model Version and the Person It Acted For in Audit Columns and Events

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Record Who Acted: Agent, Model Version and the Person It Acted For in Audit Columns and Events* (https://aicassindra.com/blogs/system_design/agent_actor_attribution_audit_events.html).

`audit.sql` creates a refunds table with an audit trigger that reads the actor from PostgreSQL custom settings and refuses changes without one; `run_probe.py` runs it statement by statement on one connection, the way a pooled session is reused. `pool_model.py` is a standard-library model of the same session for the tests.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install for `example.py` and the tests. The optional live probe needs PostgreSQL (recorded on 18.4) and `pip install -r requirements-probe.txt`; set `PG_DSN` to a scratch database, because the script drops and recreates two tables.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: with transaction-local settings the second and third requests on the session are refused for having no actor; with session-level `SET` both are accepted and recorded as the agent acting for Geetha; with a reset on check-in the second is refused again. `recorded-postgresql-18.4.txt`: two refusals for a missing actor, one for an agent change without `on_behalf_of`, and an audit row for a request that set nothing but inherited the agent identity.

## Limitations

One PostgreSQL version on Windows; pooler behaviour is modelled, not measured. Run the probe only against a disposable database. All data is synthetic. Views are my own and do not represent any employer, past or present.
