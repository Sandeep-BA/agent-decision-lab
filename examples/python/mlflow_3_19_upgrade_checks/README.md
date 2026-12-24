# mlflow_3_19_upgrade_checks

**Author: Sandeep Belgavi**

Companion to the guide *MLflow 3.19.0 Upgrade Checks: Errors, Tags and Grants* on aicassindra.com
(https://aicassindra.com/blogs/mlops/mlflow_3_19_upgrade_checks.html).

`preflight.py` finds unpaired UTF-16 surrogates in captured JSON request bodies (MLflow 3.19.0 now rejects them; 3.18.2 stored an empty tag value) and source lines that read `stack_trace` from scoring responses (removed in 3.19.0). `probe_mlflow.py` measures both changes offline; `measured_3_18_2.json` and `measured_3_19_0.json` are its outputs.

All data is synthetic (Belgavi's Book Store). No secrets are needed: `.env.example` is empty on purpose.

Files: preflight.py, probe_mlflow.py, measured_3_18_2.json, measured_3_19_0.json, test_preflight.py, expected_output.txt, requirements-3.18.txt, requirements-3.19.txt, .env.example.

## Prerequisites

Python 3.10 or newer, standard library only; recorded with Python 3.13.5 on Windows 11. probe_mlflow.py needs one environment per version: mlflow 3.18.2 or 3.19.0 with httpx 0.29.0 (requirements files); MLflow 3.19.0 requires Python 3.11 or newer.

## Run

```
python preflight.py
python preflight.py my_client.py
python -m unittest -v
pip install -r requirements-3.19.txt
python probe_mlflow.py > measured_3_19_0.json
```

## Expected output

```
{"run_id": "r1", "key": "channel", "value": "help-desk"}       lone surrogates at: none
{"run_id": "r1", "key": "channel", "value": "bad\ud800value"   lone surrogates at: ['value']
{"run_id": "r1", "key": "bad\udc00key", "value": "v"}          lone surrogates at: ['key']
{"run_id": "r1", "tags": [{"key": "customer", "value": "Geet   lone surrogates at: none
client lines reading stack_trace: [3, 4]
```

## Tests

Eight tests: lone surrogates in values, keys and nested lists, valid pairs passing, stack_trace readers, and five assertions on the recorded runs (versions, stack trace removed, silent empty tag in 3.18.2 versus 400 in 3.19.0, key error message, unchanged type errors).

## Limitations

- Only two of the twelve breaking changes are measured; the others are summarized from the release notes in the guide.
- The stack_trace search is a regular expression over source text and can miss indirect access.
