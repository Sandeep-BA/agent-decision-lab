# workflow_version_markers

**Author: Sandeep Belgavi**

Companion to the guide *Changing Agent Workflow Code While Runs Are in Flight: Version Markers, Pinned Workers and Replay Tests* on aicassindra.com
(https://aicassindra.com/blogs/system_design/agent_workflow_code_change_inflight_runs.html).

`replay.py` is a tiny replay engine with the contract durable execution engines use: workflow code yields commands, results are recorded in a history, and on replay each command must match the next recorded event. A refund workflow for Belgavi's Book Store exists in four versions: version 1, version 2 with a `fraud_check` added unguarded, version 2 behind a `patched("fraud-check")` marker, and a version 3 where the marker was removed too early. `replay_all` replays four stored histories against each version, the way a replay test in CI would.

Files: replay.py, test_replay.py, expected_output.json.

## Prerequisites

Python 3.11 or newer; tested with Python 3.13 on Windows. Standard library only. Activities are stand-ins; no model provider or payment system is called.

## Run

```
python replay.py
python -m unittest -v
```

## Expected results

The unguarded version 2 fails every stored history at command 2 (`fraud_check` where the history has `draft_decision`). The marked version 2 replays all four histories; a version 1 run waiting for approval resumes with `approval` and `issue_refund` only, and a new run records the marker and runs `fraud_check`. The version without the marker fails the old histories again. Every history starts with a `prompt_version` marker, and replay keeps the run's original prompt version even when the worker's default changed.

## Tests

Seven tests: the recorded output, the unguarded failure at command 2, the marked version replaying every history, old runs on the old path, new runs on the new path, the early marker removal failing replay, and the pinned prompt version.

## Limitations

- This is not Temporal or any other engine; there are no workers, task queues, timers or persistence.
- The engine compares command kinds and names, not activity arguments.
- Patch semantics follow the Temporal Python SDK documentation for `patched()`; check your engine's own rules before relying on the details.
