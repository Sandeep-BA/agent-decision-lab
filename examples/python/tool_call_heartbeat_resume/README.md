# A Long Agent Tool Call Needs a Heartbeat: Find a Lost Worker in Seconds and Resume From Recorded Progress

Author: **Sandeep Belgavi**.

Original teaching example, companion to *A Long Agent Tool Call Needs a Heartbeat: Find a Lost Worker in Seconds and Resume From Recorded Progress* (https://aicassindra.com/blogs/system_design/agent_long_tool_call_heartbeats.html).

`example.py` is a discrete-time simulation of the documented Temporal activity timeout rules (Start-To-Close, Heartbeat Timeout capped at Start-To-Close, worker-side throttling at the smaller of 0.8 times the heartbeat timeout and 60 s) for a tool that re-indexes 1,200 records in 12 chunks of 30 s and loses its worker after chunk 7. It also replays two attempts with heartbeat details lagging one chunk, under upsert and blind-insert writes.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: no heartbeat, crash noticed after 1,590 s and 7 chunks repeated; 90 s heartbeat, noticed after 90 s; with progress details, retry starts at chunk 8; a 15-minute heartbeat timeout under a 10-minute limit is capped and noticed after 390 s. Lagging details: 1,200 rows with upsert, 1,300 with blind insert.

## Limitations

A simulation, not a Temporal run; real SDKs flush the latest throttled heartbeat at the end of each interval and add scheduling delays. All data is synthetic. Views are my own and do not represent any employer, past or present.
