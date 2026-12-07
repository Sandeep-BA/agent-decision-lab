# Aggregate Parallel Agent Lookups: Completion Conditions, Late Results and Conflicting Answers

Author: **Sandeep Belgavi**.

Companion article: https://aicassindra.com/blogs/system_design/agent_parallel_lookup_aggregator.html

A pure-Python aggregator for one help-desk question (CASE-7301) that fans out to six synthetic lookups: completion rule, deadline, early stop on a fraud hold, tracker conflict rules and a late-result policy. It mirrors the interactive lab on the site.

## Prerequisites

Python 3.11 or later. Standard library only; `requirements.txt` is empty on purpose.

## Commands

```text
python demo.py
python -m unittest discover -v
```

The `.env.example` file is a template only and is not loaded automatically. No credentials are required.

## Fixtures and expected output

All data is synthetic (Belgavi's Book Store help-desk cases and services). Default (required lookups, 1000 ms deadline, amend): first reply at 1000 ms is pending, then answers at 1500 ms and the refund at 2600 ms, 3 versions. Discard late: 1 pending reply. Primary tracker with a 2000 ms deadline: 2 replies with the wrong delivery status. Quorum: ask a person. Fraud hold with early stop: held at 1500 ms; without early stop at 2600 ms. Every lookup with a 3000 ms deadline: 1 reply at 2600 ms. `recorded-output.json` is the output of `python demo.py` on December 7, 2026.

## Limitations

Deterministic model with fixed arrival times and no failures, retries or partial answers. Choose real completion rules from measured latencies.

Views are my own and do not represent any employer, past or present.
