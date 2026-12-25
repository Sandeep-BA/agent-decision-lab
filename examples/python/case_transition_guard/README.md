# case_transition_guard

**Author: Sandeep Belgavi**

Companion to the guide *Let the Database Refuse Case Transitions an Agent Should Not Make* on aicassindra.com
(https://aicassindra.com/blogs/system_design/agent_case_transitions_database_enforced.html).

An agent proposes six status changes for help-desk case CASE-1302 at Belgavi's Book Store. `model.py` decides each one under five enforcement layers: the prompt only, a check in the tool, a composite foreign key from `(prev_status, status)` to a transition table, the same key with a trigger that derives `prev_status` from the old row, and that trigger plus an expected-state condition (`WHERE status = ... AND version = ...`). `probe_pg.py` measures the database rules on PostgreSQL; `measured_pg.json` is its recorded output. `vectors.json` holds 120 inputs that the interactive lab must reproduce.

All data is synthetic. No secrets are needed: `.env.example` only names a disposable local database.

Files: model.py, probe_pg.py, measured_pg.json, vectors.json, test_model.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer; `model.py` and the tests use the standard library only (recorded with Python 3.13.5 on Windows 11). The probe needs PostgreSQL 18 (recorded on 18.4) and psycopg 3.3.11 from requirements.txt.

## Run

```
python model.py
python -m unittest -v
pip install -r requirements.txt
PG_DSN="host=127.0.0.1 port=5491 user=postgres dbname=postgres" python probe_pg.py
python model.py --vectors > vectors.json
```

## Expected output

See `expected_output.txt`. With the tool writing `prev_status` from the model's own words, the plain foreign key lets two illegal closes through. With a trigger it refuses them, but a close decided on a stale read still lands. Only the expected-state condition refuses it.

## Tests

Eight tests: each layer's verdicts, the second refund after a concurrent write, forged and NULL `prev_status`, the stale close, the recorded PostgreSQL results, the 120 shared vectors and invalid input.

## Limitations

- One case, one transition table, six fixed proposals and one concurrent staff write. Deadlocks, retries and multi-row updates are not modelled.
- The race in `probe_pg.py` runs two threads once; which writer wins is not controlled, so rerunning it can swap the two rows of that result.
- The database rules are encoded from one PostgreSQL 18.4 run on Windows, not executed by the model.
