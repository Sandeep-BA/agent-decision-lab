# The Inbox Forgets Before the Sender Stops Retrying: Size Dedup Retention From the Redelivery Horizon

Author: **Sandeep Belgavi**.

Original teaching example for https://aicassindra.com/blogs/system_design/agent_command_inbox_retention_window.html.

`example.py` models an idempotent consumer (an inbox table) that remembers each processed command key for a retention period. Each delivery in `fixtures.json` names the hour it arrives, the command id, the business intent and the path that delivered it: the first send, a producer retry, a dead-letter redrive, a consumer offset reset or an agent re-plan that issues a new command id for the same intent. The model reports which deliveries were skipped and which effects were applied a second time, and `required_retention` adds up the longest redelivery path.

## Prerequisites

CPython 3.11 or newer (recorded with 3.13.5 on Windows 11). No broker, database or model is contacted.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json` holds the metrics for each fixture. The same seven scenarios are the presets of the interactive lab on aicassindra.com, and the site test asserts the same numbers against the lab model.

## Limitations

A timing model of one consumer. It does not model concurrent consumers racing on the same key, transaction isolation of the inbox insert, or a broker's own deduplication window. All data is synthetic. Views are my own and do not represent any employer, past or present.
