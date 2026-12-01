# Separate Agent Queries From Commands to Make Retries Safer

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Separate Agent Queries From Commands to Make Retries Safer* (https://aicassindra.com/blogs/system_design/agent_tools_command_query_separation.html).

`example.py` replays tool-call sequences that models and tool hosts really produce (a retry after a client timeout, a duplicate parallel call, availability checks while planning, a host-side cache) against a mixed `check_and_reserve` tool and against a split design: a pure query plus a `reserve_copy(request_id, ...)` command that replays the first outcome for a repeated request id.

## Prerequisites

CPython 3.11 or newer (recorded with 3.13.5). Standard library only.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json` (output of `python example.py`). The mixed tool reserves 2 copies after a retry or a duplicate and 3 after two planning checks, starving the next customer; the split design reserves exactly one copy per request in every sequence.

## Limitations

One title, three copies, in-memory state and no concurrency between customers. Real services also need the command to run in a database transaction, as the article shows. All data is synthetic. Views are my own and do not represent any employer, past or present.

## Configuration

The accompanying `.env.example` documents optional settings. Offline tests need no secrets.
