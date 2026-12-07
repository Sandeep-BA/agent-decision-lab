# Normalize Every Intake Channel Into One Canonical Case Before an Agent Reads It

Author: **Sandeep Belgavi**.

Companion article: https://aicassindra.com/blogs/system_design/agent_intake_normalizer_canonical_case.html

A format router and three translators (email, chat, web form) that produce one versioned canonical case, extract order references by pattern and record single, none or ambiguous instead of guessing. A naive last-match extractor runs beside them in the tests for contrast.

## Prerequisites

Python 3.11 or later. Standard library only; `requirements.txt` is empty on purpose.

## Commands

```text
python demo.py
python -m unittest discover -v
```

The `.env.example` file is a template only and is not loaded automatically. No credentials are required.

## Fixtures and expected output

All data is synthetic (Belgavi's Book Store help-desk cases and services). Geetha's email: ORD-55102, single, quote and signature removed, time converted to UTC. Tanishka's chat: ORD-55190 and ORD-55191, ambiguous, order tools blocked. Dinky's form: the typed 55223 is not prefixed, status none. The naive extractor picks ORD-41877 (from the quoted history) and ORD-55191. `recorded-output.json` is the output of `python demo.py` on December 7, 2026.

## Limitations

The email parser handles single-part plain text only and one reply-marker style. Real channels vary; build fixtures from your own collected messages.

Views are my own and do not represent any employer, past or present.
