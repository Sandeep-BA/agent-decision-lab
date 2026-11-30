# Skill Discovery Must Run Inside the Turn Sandbox: Codex PR 59291 and Access-Keyed Caches

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Skill Discovery Must Run Inside the Turn Sandbox: Codex PR 59291 and Access-Keyed Caches* (https://aicassindra.com/blogs/llm_security/codex_skill_discovery_turn_permissions.html).

`example.py` is an original Python model of the gap fixed in openai/codex pull request 59291, not Codex code. It creates a synthetic workspace with an allowed project folder and a denied downloads folder holding an unreviewed skill, and compares three discovery designs: an unrestricted walk, a restricted walk with a cache keyed by turn and roots, and a restricted walk whose cache key includes the access fingerprint.

## Prerequisites

CPython 3.11 or newer (recorded with 3.13.5 on Windows 11). Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

The tests assert which steps leak the denied skill for each design and that the access-keyed cache is reused when access returns.

## Limitations

A model of the design, not of Codex internals. Path checks resolve symlinks through pathlib; a production sandbox should enforce access in the operating system as well. All data is synthetic. Views are my own and do not represent any employer, past or present.
