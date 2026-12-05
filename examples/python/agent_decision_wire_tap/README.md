# Copy Agent Decisions to an Audit Channel With a Wire Tap That Cannot Block

Author: **Sandeep Belgavi**.

Companion article: https://aicassindra.com/blogs/system_design/agent_decision_wire_tap.html

A non-blocking wire tap with drop accounting and copy isolation, plus a virtual-clock comparison of drop-on-full and blocking enqueue for a burst of synthetic decisions.

## Prerequisites

Python 3.11 or later. Standard library only; `requirements.txt` is intentionally empty of third-party packages.

## Commands

```text
python demo.py
python -m unittest discover -v
```

The `.env.example` file is a template only and is not loaded automatically. No credentials are required.

## Fixtures and expected output

The virtual-clock model sends 200 synthetic decisions 0.01 ms apart into a tap queue of 20 with one grader taking 50 ms per record. Expected: drop-on-full accepts 21 (20 queued plus 1 in service) and drops 179 with no main-path waiting; blocking enqueue makes the burst take 8.95 virtual seconds. The threaded test checks that `publish` returns quickly with a stalled observer and that observers cannot mutate the caller record.

## Limitations

Timings in the virtual model are declared, not measured. The threaded tap is an in-process sketch: copies are lost on process exit, so required audit records belong in a transactional outbox, not here.

Views are my own and do not represent any employer, past or present.
