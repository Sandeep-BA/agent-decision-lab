# A Sandboxed Tool Named list Never Runs: Builtins Shadow Tool Names in Code-Mode Agents

Author: **Sandeep Belgavi**.

Original teaching example, companion to *A Sandboxed Tool Named list Never Runs: Builtins Shadow Tool Names in Code-Mode Agents* (https://aicassindra.com/blogs/agents/code_mode_tool_names_shadowed_by_builtins.html).

`names.py` checks tool names before they are exposed to a code-mode sandbox: Python builtins (the reserved set pydantic-ai uses), hard keywords, non-identifiers, dunder names and duplicates, and shows a prefix fix. `probe_monty.py` records which wins in pydantic-monty 1.6.0 and in CPython when a host function shares a builtin name.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install for `example.py` and the tests. The optional probe needs `pip install -r requirements-probe.txt` (pydantic-monty 1.6.0); it runs offline.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: `list`, `open`, `dict` and `input` are refused as builtins, `refund-status` as not an identifier, `lookup_order` as registered twice; `fetch` and `match` pass; after prefixing with `shop_` only `shop_refund-status` remains. `recorded-pydantic-monty-1.6.0.json`: in Monty `list()` returned `[]` without calling the host, `fetch()` called the host; in CPython a global `list` was called.

## Limitations

`dir(builtins)` differs between Python versions, so the pinned output is checked on CPython 3.13 only. No model is called. All data is synthetic. Views are my own and do not represent any employer, past or present.
