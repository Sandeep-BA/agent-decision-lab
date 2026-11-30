# An Agent Can Act on State Another Saga Will Compensate: Pending Flags and Version Checks at Commit

Author: **Sandeep Belgavi**.

Original teaching example for https://aicassindra.com/blogs/system_design/agent_reads_saga_intermediate_state.html.

`example.py` models a Belgavi's Book Store order saga that reserves copies of a book and later completes or compensates, and a reorder agent that reads availability, takes a while to decide and may commit a supplier purchase order. Three read modes are compared: a raw availability number, availability with a pending-reservation flag that the agent defers on, and a version check at commit. `sweep` counts, over read minutes 0 to 59, how many decisions rest on a value the saga undoes and how many commit a value that changed after it was read.

## Prerequisites

CPython 3.11 or newer (recorded with 3.13.5 on Windows 11). No service or model is contacted.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json` holds the metrics for each scenario in `fixtures.json` and both sweeps. The same seven scenarios are presets of the interactive lab on aicassindra.com, and the site test asserts the same numbers against the lab model.

## Limitations

One stock row, one saga and one agent, whole-minute times and a single re-read after a rejected commit. It does not model several sagas on one row, partial compensation or replica lag. All data is synthetic. Views are my own and do not represent any employer, past or present.
