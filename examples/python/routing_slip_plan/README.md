# Carry an Agent Plan as a Routing Slip: Validate the Itinerary Once, Then Let Each Step Only Advance It

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Carry an Agent Plan as a Routing Slip: Validate the Itinerary Once, Then Let Each Step Only Advance It* (https://aicassindra.com/blogs/system_design/agent_plan_routing_slip.html).

`slip.py` keeps an agent-proposed plan honest after it is approved. `validate` checks the itinerary against a step registry (each step's prerequisites, argument names, a refund ceiling and a step limit); `issue` signs it with HMAC-SHA256 over canonical JSON (key from `ROUTING_SLIP_KEY`); `process` lets a step run only when the cursor points at it, appends its result and advances the cursor without mutating the input; `compensation_plan` lists undo actions for completed steps, newest first. `example.py` walks a five-step refund plan for `CASE-4127`.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: a reordered plan with a 900 refund gets three validation errors; after three steps the cursor is 3; `issue_refund` cannot skip ahead; raising the refund amount in the signed itinerary breaks the signature; a failed `notify_customer` stops the slip and the compensation plan is `release_refund`.

## Limitations

One process and in-memory slips. A real system also needs durable storage of each slip version, key rotation and a dead-letter path for slips that stop. All data is synthetic. Views are my own and do not represent any employer, past or present.
