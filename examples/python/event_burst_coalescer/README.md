# Coalesce Bursts of Domain Events Before Waking an Agent: Quiet Window, Maximum Wait and a Version Check

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Coalesce Bursts of Domain Events Before Waking an Agent: Quiet Window, Maximum Wait and a Version Check* (https://aicassindra.com/blogs/system_design/agent_event_burst_coalescing.html).

`example.py` holds the per-entity burst record, the quiet-window and maximum-wait rules, a replay over a synthetic clock, and the send tool's version precondition. `fixtures.json` is one 80-second burst of 12 events for one order.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: 12 wake-ups per event; 5 with a 10 s quiet window and 120 s maximum wait (first at 26 s); 1 with 20 s and 120 s (at 100 s); 2 with 20 s and 60 s (first at 60 s). A send based on version 14 is refused when the order is at 15.

## Limitations

One process, one synthetic stream, a 1 s tick. Production needs per-entity partitioning, durable burst records and offset commits after the record is saved, as the guide describes. All data is synthetic. Views are my own and do not represent any employer, past or present.
