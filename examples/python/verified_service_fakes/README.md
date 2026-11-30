# Test Agent Workflows Against Verified Fakes: One Contract Suite for the Fake and the Real Service

Author: **Sandeep Belgavi**.

Original teaching example for https://aicassindra.com/blogs/system_design/agent_workflow_verified_service_fakes.html.

`example.py` simulates a returns API in process: `Sandbox(1)` and `Sandbox(2)` stand in for the real service before and after a change, `VerifiedFake` is an in-memory implementation of version 1, and `HandMock` returns 201 for anything. `CONTRACTS` is one suite of ten request sequences with expected status codes, run against each implementation. `agent_refund_workflow` is the deterministic tool-call layer under an agent, with a deliberate bug: a retry reuses an idempotency key with a changed body.

## Prerequisites

CPython 3.11 or newer (recorded with 3.13.5 on Windows 11). Nothing is installed and no network is used.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: the hand mock passes 4 of 10 contracts, the fake and the version 1 sandbox pass 10, the version 2 sandbox passes 9; the reused-key retry returns 201 from the mock and 409 from the fake; drift against version 2 is exactly one contract.

## Limitations

The sandbox is a simulation written for teaching, not a real service. A real contract suite also checks response bodies and runs against a deployed sandbox on a schedule. All data is synthetic. Views are my own and do not represent any employer, past or present.
