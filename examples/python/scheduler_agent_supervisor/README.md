# scheduler_agent_supervisor

**Author: Sandeep Belgavi**

Companion to the guide *Scheduler Agent Supervisor for Agent Runs: Step Records, Leases and a Supervisor That Decides* on aicassindra.com
(https://aicassindra.com/blogs/system_design/agent_scheduler_supervisor_step_records.html).

`supervisor_sim.py` is a deterministic simulation of the Scheduler Agent Supervisor pattern applied to help-desk cases at Belgavi's Book Store. The scheduler writes one step record per planned step (classify the request, check the return window, issue a store credit, draft the reply). Workers claim a step with a 30-second lease and write the result. A supervisor sweeps every 10 seconds and decides what to do with expired leases. A scripted fault set is replayed against three supervisor variants:

- `blind`: reset expired steps and accept unconditional writes;
- `versioned`: every write is conditional on the record version;
- `versioned_reconcile`: as versioned, and a step with an external effect is reconciled by its idempotency reference before it is retried.

Faults: a stalled worker on CASE-9100 finishes after its lease expired; the worker on CASE-9101 issues the credit and dies; CASE-9102's classification crashes three times.

Files: supervisor_sim.py, test_supervisor_sim.py, expected_output.json, requirements.txt, .env.example.

## Prerequisites

Python 3.11 or newer; recorded with Python 3.13.5 on Windows 11. Standard library only. No model or queue is called.

## Run

```
python supervisor_sim.py
python -m unittest -v
```

## Expected results

| Variant | Duplicate credits | Late result overwrote | Late result rejected | Attempts | Done / escalated |
| --- | --- | --- | --- | --- | --- |
| blind | 1 | 1 | 0 | 13 | 8 / 1 |
| versioned | 1 | 0 | 1 | 13 | 8 / 1 |
| versioned_reconcile | 0 | 0 | 1 | 12 | 8 / 1 |

CASE-9102 is escalated at 90 seconds, and its three later steps never start. `expected_output.json` includes every event line.

## Tests

Six tests: the recorded output, each variant's distinguishing counts, the escalation, and a fault-free run in which all 12 steps finish exactly once.

## Limitations

- One process, one-second ticks and scripted faults; no real clock, database or workers.
- The supervisor is a single instance; leader election for the supervisor itself is not modelled.
- Reconciliation assumes the downstream system can be queried by idempotency reference.
- The counts show how the variants differ on this script, not measurements of a production system.
