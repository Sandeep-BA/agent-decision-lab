# Validate Tool Arguments Before Asking for Approval, and Keep Spent Budget Across a Restore

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Validate Tool Arguments Before Asking for Approval, and Keep Spent Budget Across a Restore* (https://aicassindra.com/blogs/agents/openai_agents_alpha8_validate_before_approval.html).

`runtime.py` is a synthetic agent runtime, not the OpenAI Agents SDK. A fixed script of model samples asks for a refund twice with invalid arguments, then validly, then makes three lookups and answers. It compares validating strict arguments before the approval prompt with asking the reviewer first, and a request budget that keeps its spent allowance across checkpoint restores with one that starts fresh in each process.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`. Asking the reviewer first produces 3 approval prompts, 2 of them for arguments that then fail validation; validating first produces 1. With a 5-request budget, the carried budget stops the run at 5 requests however many times the process restarts; a fresh budget per process allows 7 requests after 2 restarts.

## Limitations

No SDK call is made and no claim is made about SDK internals beyond its v0.24.0-alpha.8 release notes and budgeted-recovery guide; the runtime only counts the two orderings. All data is synthetic. Views are my own and do not represent any employer, past or present.
