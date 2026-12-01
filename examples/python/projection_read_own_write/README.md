# An Agent Reads a Projection Before Its Own Write Lands: Return the Write Position and Wait for It

Author: **Sandeep Belgavi**.

Original teaching example, companion to *An Agent Reads a Projection Before Its Own Write Lands: Return the Write Position and Wait for It* (https://aicassindra.com/blogs/system_design/agent_projection_read_own_write_position.html).

`model.py` replays agent turns at Belgavi's Book Store against a CQRS service whose projection applies events in order after a seeded delay and can stall. Each turn records a return and then reads the case view under one of three strategies: read at once, wait for the write position (with a timeout policy), or read the write model. The same model runs in the browser lab at https://aicassindra.com/labs/system_design/projection_read_own_write.html.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json` holds the metrics of every preset. Reading at once makes 28 stale decisions and 28 duplicate returns out of 40 turns; with write-side deduplication the 28 resends are suppressed but the 28 stale decisions remain. Waiting for the position makes none, with a mean wait of 35 ms. With a 1,500 ms stall, 21 waits time out: reading the write model keeps all 40 replies correct, reporting pending gives 21 pending replies, acting on the stale view gives 21 duplicates.

## Limitations

One writer stream, one in-order projector, one read per turn; a stale read always leads to a resend. Delays are seeded draws, not measurements of any event store. All data is synthetic. Views are my own and do not represent any employer, past or present.
