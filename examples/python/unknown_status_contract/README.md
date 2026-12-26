# unknown_status_contract

**Author: Sandeep Belgavi**

Companion to the guide *When a Tool Returns a Status Your Agent Does Not Know* on aicassindra.com
(https://aicassindra.com/blogs/system_design/agent_unknown_status_value_contract.html).

The case service of Belgavi's Book Store starts sending `awaiting_supplier`, a status the agent's tool was never told about. `contract.py` runs six cases through four reader policies (reject the list, drop the row, substitute a default, keep the raw value as unknown) and two write-back styles, and counts what the agent sees, gets wrong and overwrites. `pydantic_probe.py` shows the same first step in pydantic: one unknown enum value fails a list of four rows.

All data is synthetic. No secrets are needed; `.env.example` holds no credentials.

Files: contract.py, pydantic_probe.py, vectors.json, measured_pydantic.json, test_contract.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer. contract.py needs the standard library only; the probe needs pydantic 2.14.4 (recorded with Python 3.13).

## Run

```
pip install -r requirements.txt
python contract.py
python pydantic_probe.py
python -m unittest -v
python contract.py --vectors > vectors.json
```

## Expected output

`expected_output.txt`: the strict list shows 0 of 6 cases, dropped rows show 4, the default shows 6 but overwrites 2 statuses on a full-object write, and the preserved value escalates 2 cases and overwrites none.

## Tests

Eight tests: each policy, both write styles, the updated reader, invalid settings, `vectors.json` is current, and the pydantic behaviour (skipped if pydantic is missing).

## Limitations

- The agent is a fixed rule (add a note to every case shown as open), not a language model.
- One new value in one enum. Renamed fields, removed values and changed meanings need other checks.
- The substitute value is `open`; a different default moves the damage, it does not remove it.
