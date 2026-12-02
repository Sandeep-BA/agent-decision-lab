# Deferred Tool Loading and the Prompt Cache: Keep the Tools Section Fixed and Let Discovered Definitions Join the Conversation

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Deferred Tool Loading and the Prompt Cache: Keep the Tools Section Fixed and Let Discovered Definitions Join the Conversation* (https://aicassindra.com/blogs/agents/agent_tool_catalog_on_demand_loading.html).

`catalog.py` builds a synthetic catalog of 120 Belgavi's Book Store tools, counts the tokens of their definitions, keeps a small always-on set, and ranks tools for a request with a deterministic BM25 search, with and without reviewed keywords. `example.py` measures selection recall on 20 labelled requests, and models a 12-turn conversation three ways (full catalog, discovered definitions appended inline, discovered definitions inserted into the tools section) to show which tokens a prefix cache can reuse.

## Prerequisites

CPython 3.11 or newer and the pinned `tiktoken`. No credentials are needed; `.env.example` lists the only optional setting, if any.

## Commands

From this directory:

```text
python -m pip install -r requirements.txt
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: the full catalog is 13,892 tokens per request and the always-on set of 7 tools is 590. Plain BM25 finds the right tool in the top 1 / 3 / 5 for 6 / 8 / 15 of 20 requests; with reviewed keywords 14 / 17 / 18. In the prefix-cache model the full catalog carries 201,204 context tokens over 12 turns and reprocesses 18,692; appending discovered definitions inline carries 58,051 and reprocesses 7,537; inserting them into the tools section carries the same 58,051 but reprocesses 19,542, because every load changes the prefix.

## Limitations

BM25 over a synthetic catalog with fixed requests, not a hosted tool search and not a model choosing tools. Token counts use one tiktoken encoding. The cache model ignores minimum cacheable lengths, breakpoints, expiry and pricing; it shows where each design changes the prefix. All data is synthetic. Views are my own and do not represent any employer, past or present.
