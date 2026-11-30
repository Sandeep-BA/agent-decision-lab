# What Anthropic Found About Agent Memory: Let the Model Choose Notes, Check Them Offline, Give Each Writer Its Own Page

Author: **Sandeep Belgavi**.

Original teaching example, companion to *What Anthropic Found About Agent Memory: Let the Model Choose Notes, Check Them Offline, Give Each Writer Its Own Page* (https://aicassindra.com/blogs/agents/agent_memory_notes_verified_offline.html).

`example.py` implements three practices from Anthropic's 6 November 2026 memory study on synthetic help-desk data: notes that cite a transcript line and quote it, an offline review that flags notes whose quote is not on the cited line or whose names and numbers are not in the quote, a small always-loaded index of supported notes, and a comparison of three agents writing one shared table against one page per publisher.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: notes N1, N2 and N4 supported, N3 flagged (it attributes another publisher's window), N5 flagged (no source); a 185-character index; the shared table keeps 6 of 18 facts, pages keep 18 of 18.

## Limitations

The review is a deterministic quote check, not a model judging notes; it catches misattribution and missing sources, not every wrong claim. All data is synthetic. Views are my own and do not represent any employer, past or present.
