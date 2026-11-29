# Upcast Old Agent Decision Events on Read So Replays Survive Each Prompt Release

Author: **Sandeep Belgavi**.

Original teaching example for https://aicassindra.com/blogs/system_design/agent_decision_event_upcasting.html.

`example.py` keeps a synthetic history of `RefundDecided` events in three schema versions and lifts each one to the latest version on read with a chain of pure upcasters (v1 to v2 to v3). Amounts move from decimal strings to integer cents with `Decimal`, and facts an old event never recorded (prompt version, evidence) are marked `unknown-before-v3` instead of being recomputed. `project()` builds a read model from the upcast events.

## Prerequisites

CPython 3.11 or newer (recorded with 3.13.5).

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json` is the projection: refund cents per case and the number of decisions without a recorded prompt version.

## Limitations

One event type and an in-memory list; a real store also needs upcasters per event type and a test that replays recorded production fixtures. All data is synthetic. Views are my own and do not represent any employer, past or present.
