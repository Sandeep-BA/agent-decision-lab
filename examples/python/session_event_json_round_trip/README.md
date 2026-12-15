# session_event_json_round_trip

**Author: Sandeep Belgavi**

Companion to the guide *ADK Java 2.0 Session Stores: A Round-Trip Test for Workflow and Resume Fields* on aicassindra.com
(https://aicassindra.com/blogs/agents/agent_session_store_event_round_trip.html).

ADK Java 2.0.0's upgrade notes say a custom session store must keep `output`, `nodeInfo`, `isolationScope` and `actions.route` for workflows, and `actions.agentState` and `actions.endOfAgent` for resumable runs, under the JSON names and shapes `Event.toJson()` writes. They warn against `JSONB` on PostgreSQL and against integers read back as floats. `round_trip.py` turns that into a test you can point at a database: six event-shaped fixtures with awkward values are written to a `json` and a `jsonb` column, read back as text and compared with a type-strict comparison (3 is not 3.0, an empty list is not null, a missing key is not null, -0.0 is not 0.0). It also checks a `json` column with a generated `jsonb` copy for indexing.

The fixtures are hand-written JSON in the shape of ADK events for a fictional book store; ADK itself is not needed.

Files: round_trip.py, test_round_trip.py, recorded_run.json, requirements.txt, .env.example.

## Prerequisites

- Python 3.10 or newer; `pip install -r requirements.txt` (psycopg 3.2.10).
- A scratch PostgreSQL database reachable through the standard libpq variables in `.env.example`. Recorded against PostgreSQL 18.4 on Windows 11. The script creates temporary tables only.

## Run

```
python -m venv .venv
.venv/bin/pip install -r requirements.txt      # Windows: .venv\Scripts\pip
export PGHOST=127.0.0.1 PGPORT=5432 PGUSER=postgres PGDATABASE=postgres
python round_trip.py
python -m unittest -v
```

## Expected results

From `recorded_run.json` (PostgreSQL 18.4):

- `json` column: all six fixtures unchanged.
- `jsonb` column: five fixtures change text and key order, for example `{"author", "actions", "nodeInfo"}` instead of the written order; `numbers_as_written` also changes value under the strict comparison (`1e2` becomes `100`, `1.0E-7` becomes `0.00000010`, `-0.0` becomes `0.0`). Only `route_absent` survives unchanged.
- Generated `jsonb` copy: the row is found through the GIN index and the restored `json` text is unchanged.
- `{"route": []}`, `{"route": null}` and `{}` stay distinguishable: key present and `array`, key present and `null`, key absent.

## Tests

Five offline tests cover the comparison rules. A sixth, which runs when `PGHOST` is set, compares a live run with the recording.

## Limitations

- Drivers parse numbers differently: psycopg returned `1e2` from `json` as `100.0` and from `jsonb` as `100`. Test your own stack's reader, which is what restores events.
- This checks the column type only. Mapping code (ORMs that turn empty lists into NULL, serializers that drop nulls) is the other half; add the same fixtures to your store's own round-trip test, as the guide shows in Java.
