# A Field Added Upstream Reaches the Model: Project Agent Tool Results Through a Reviewed Allowlist

Author: **Sandeep Belgavi**.

Original teaching example, companion to *A Field Added Upstream Reaches the Model: Project Agent Tool Results Through a Reviewed Allowlist* (https://aicassindra.com/blogs/system_design/agent_tool_result_field_allowlist.html).

`projection.py` projects synthetic order lookups through a versioned field allowlist before an agent sees them, reports dropped and missing fields, detects fields an upstream release added, and replays recorded decisions with the current and a candidate projection. `decide` is a deterministic stand-in for the model that reacts to any field it is shown.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install for `example.py` and the tests.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: the model sees five allowlisted fields plus `projection_version: 3`; the four new upstream keys (`internal`, `internal.warehouse_note`, `loyalty_tier`, `risk_score`) are reported as additions; exposing `risk_score` changes 3 of 12 recorded decisions (BB-9002, BB-9006, BB-9011 from approve to escalate) and exposing `loyalty_tier` changes 1 (BB-9005 from escalate to approve).

## Limitations

The decision function is a stub, not a model; in a real replay you call the model with recorded inputs. Value and unit changes in existing fields are not detected. All data is synthetic. Views are my own and do not represent any employer, past or present.
