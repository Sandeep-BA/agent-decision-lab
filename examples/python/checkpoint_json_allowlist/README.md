# checkpoint_json_allowlist

**Author: Sandeep Belgavi**

Companion to the guide *LangGraph Checkpoint 4.4.1 Checks Legacy lc 1 Rows Against allowed_json_modules* on aicassindra.com
(https://aicassindra.com/blogs/agents/langgraph_checkpoint_4_4_1_legacy_lc1_allowlist.html).

`scan_rows.py` walks synthetic checkpoint rows of type `json` (threads CASE-6001 to CASE-6004), finds
legacy `lc: 1` constructor envelopes, loads each row with langgraph-checkpoint's `JsonPlusSerializer`, and
reports which values came back as raw envelope dictionaries together with the exact `allowed_json_modules`
entry each would need. `probe_versions.py` loads the same envelopes on whichever version is installed; its
results on 4.4.0 and 4.4.1 are recorded in `recorded_probe_4.4.0.json` and `recorded_probe_4.4.1.json`.

Files: scan_rows.py, probe_versions.py, test_scan_rows.py, expected_output.json, recorded_probe_4.4.0.json, recorded_probe_4.4.1.json, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer; recorded with Python 3.13.5 on Windows 11 with the pinned packages in requirements.txt.

## Run

```
python -m venv .venv
.venv\Scripts\activate   (Windows; on Linux or macOS: source .venv/bin/activate)
pip install -r requirements.txt
python scan_rows.py
python scan_rows.py --allow langchain_core.agents.AgentAction
python probe_versions.py
python -m unittest -v
```

## Expected output

`expected_output.json` is the scan with no allowlist. Messages load; CASE-6002 and CASE-6003 stay raw and
name the entries they need, for example `["langchain_core", "agents", "AgentAction"]`.

## Tests

Five tests, all passing with langgraph-checkpoint 4.4.1 and langchain-core 1.9.5: the pinned version is checked, messages load without an allowlist, unlisted classes stay raw and name their entry, the exact import path unblocks one class, and a legacy id used as the entry does not match.

## Limitations

- Synthetic rows only. Run it against a copy of your checkpoint table in staging, never production.
- Only the `json` row type is scanned; msgpack rows are reported and skipped.
- `probe_versions.py` sets a fake environment variable for the secret envelope; on both versions it revived to None.
