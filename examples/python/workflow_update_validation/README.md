# workflow_update_validation

**Author: Sandeep Belgavi**

Companion to the guide *Human Corrections to Running Agent Workflows: Validated Updates, Not Signals* on aicassindra.com
(https://aicassindra.com/blogs/system_design/agent_workflow_updates_vs_signals.html).

`case_workflow.py` is a help-desk case workflow for a fictional book store. It holds two fields and a revision counter and accepts corrections two ways: as a signal, which can only log what it did, and as an update whose validator rejects unknown fields, stale revisions and closed cases before anything reaches history. `run_corrections.py` starts Temporal's local development server through the Python SDK, sends five corrections and prints what each sender saw, the final state and the update and signal events in history.

Files: case_workflow.py, run_corrections.py, test_case_workflow.py, recorded_run.json, requirements.txt, .env.example.

## Prerequisites

- Python 3.10 or newer; recorded with Python 3.13.5 on Windows 11.
- `pip install -r requirements.txt` (temporalio 1.38.0).
- For `run_corrections.py` and the end-to-end test: network access on first use, because `WorkflowEnvironment.start_local()` downloads the Temporal CLI. The recording used CLI 1.10.2 (Server 1.32.3). No account or credentials are needed.

## Run

```
python -m venv .venv
.venv/bin/pip install -r requirements.txt      # Windows: .venv\Scripts\pip
python run_corrections.py
python -m unittest -v                          # offline validator tests
RUN_TEMPORAL=1 python -m unittest -v           # adds the end-to-end test
```

## Expected results

From `recorded_run.json`:

| Correction | What the sender saw |
| --- | --- |
| Signal, field name `refund_reson` | returned without error; the workflow logged `signal ignored` |
| Update, same typo | rejected: `ValueError: unknown field refund_reson` |
| Update, valid, id `corr-geetha-1` | revision 1 |
| Same update id again | revision 1, applied once |
| Update based on revision 0 after revision 1 | rejected: `ValueError: stale: based on revision 0, case is at 1` |

History afterwards: one `workflow_execution_update_accepted` and one `workflow_execution_update_completed` event, and 2 `workflow_execution_signaled` events (the ignored correction and the close signal).

## Tests

Five offline tests call the validator and handlers directly: unknown field, stale revision, closed case, a valid correction and the ignored signal. The end-to-end test, enabled with `RUN_TEMPORAL=1`, runs the scenario and compares it with the recording.

## Limitations

- One worker on a local dev server with in-memory persistence; nothing here measures performance.
- Validators cannot be async, so checks that need I/O belong in the handler, after acceptance.
- Update-id deduplication across continue-as-new needs the workflow to carry seen ids; not shown here.
