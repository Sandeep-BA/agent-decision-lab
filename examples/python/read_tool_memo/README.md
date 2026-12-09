# read_tool_memo

**Author: Sandeep Belgavi**

Companion to the guide *Memoize Read-Only Agent Tool Calls Within One Run, and Drop Entries the Run Itself Writes* on
aicassindra.com (https://aicassindra.com/blogs/agents/agent_read_tool_memo_per_run.html).

A per-run memo for read-only agent tools. Each tool declares whether it is read-only, whether it may be memoized
(polling tools may not) and which entities a call touches. Keys are the tool name plus JSON with sorted keys. A write
removes every entry that read an entity the write touches. Errors are never stored, and hits return a copy.

The example replays a synthetic trace of fourteen tool calls one run made for CASE-6410 (Jenya's return of a book with
a torn dust jacket) in four modes and compares every result with an unmemoized backend.

Files: `memo.py` (`ToolSpec`, `canonical_key`, `naive_key`, `RunMemo`, `BookStoreBackend`, `TRACE`, `replay`),
`test_memo.py`, `expected_output.json` (output of `python memo.py`).

## Prerequisites

Python 3.11 or newer, standard library only. Tested with Python 3.13. No model is called.

## Run

```
python memo.py
python -m unittest -v
```

| Memo | Backend calls | Memo hits | Stale results |
| --- | --- | --- | --- |
| None | 14 | 0 | 0 |
| `str(args)` key, no invalidation | 7 | 7 | 2 |
| Canonical key, no invalidation | 6 | 8 | 2 |
| Canonical key, invalidate on own writes | 7 | 7 | 0 |

## Limitations

- The memo lives for one run. Writes made by other sessions during the run are not seen; use a snapshot version or
  re-read before any decision that depends on fresh data.
- Entity keys are declared by hand per tool. A write that cannot describe what it touches should clear the whole memo.
- The trace is synthetic. Replay recorded traces of your own runs before turning a memo on.
