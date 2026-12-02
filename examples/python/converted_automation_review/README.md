# LocalAI 5.0 Converts Old Agents With Triggers and Connectors Switched Off: Re-Enable Each From the Conversion Report

Author: **Sandeep Belgavi**.

Original teaching example, companion to *LocalAI 5.0 Converts Old Agents With Triggers and Connectors Switched Off: Re-Enable Each From the Conversion Report* (https://aicassindra.com/blogs/llm/localai_5_converted_automation_disabled.html).

`review.py` reads a conversion report in the shape LocalAI 5.0.0 documents for `GET /api/chats/conversion` (kind, name, status of converted, skipped, failed or dropped, and reason) plus the operator's own inventory of what the old installation did. It produces findings that need a decision and a one-switch-per-step enable plan, connectors before the triggers that use them, with the check to pass before the next step.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install. No credentials are needed; `.env.example` lists the only optional setting, if any.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: 11 report items produce 9 findings (dropped, failed, renamed, a trigger that fell back to UTC, a Telegram allowlist entry left out, a scheduled reminder missing from the report) and a 4-step enable plan in which 2 steps wait on findings.

## Limitations

Synthetic fixtures written with the documented field names; the exact JSON layout of a real report may differ, so adapt `load` to the response you get. No LocalAI server is contacted. All data is synthetic. Views are my own and do not represent any employer, past or present.
