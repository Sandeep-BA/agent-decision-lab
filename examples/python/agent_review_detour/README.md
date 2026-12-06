# Send Agent Decisions Through a Review Detour You Can Switch On and Off

Author: **Sandeep Belgavi**.

Companion article: https://aicassindra.com/blogs/system_design/agent_decision_review_detour.html

A pure-Python router and tick simulation of a switchable review detour for 30 synthetic help-desk decisions (CASE-6001 to CASE-6030), with entry rules, reviewer throughput, a wait limit, hold or release on timeout, and an optional exit streak. It mirrors the interactive lab on the site.

## Prerequisites

Python 3.11 or later. Standard library only; `requirements.txt` is empty on purpose.

## Commands

```text
python demo.py
python -m unittest discover -v
```

The `.env.example` file is a template only and is not loaded automatically. No credentials are required.

## Fixtures and expected output

Default (refunds only, 5 reviews per 10 ticks, wait limit 6, release): 19 detoured, queue peak 5, 4 caught, 2 escaped, 1 released, last event at tick 36. Hold: 5 caught, 1 escaped, 3 overdue, longest wait 8. Every decision: 12 released, 2 caught, 4 escaped. Exit after 3 clean reviews: detour off at tick 16, 3 caught, 3 escaped. `recorded-output.json` is the output of `demo.py` on December 6, 2026.

## Limitations

Deterministic model with one fixture, an arrival-order reviewer who never errs, and wrong decisions known in advance. It recommends nothing about real staffing; measure your own throughput.

Views are my own and do not represent any employer, past or present.
