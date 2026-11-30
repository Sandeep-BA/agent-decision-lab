# Guard Rejection Rates Are an Agent Drift Signal: Per-Rule Control Limits Before and After a Model Change

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Guard Rejection Rates Are an Agent Drift Signal: Per-Rule Control Limits Before and After a Model Change* (https://aicassindra.com/blogs/observability/agent_guard_rejection_rate_drift.html).

`monitor.py` builds per-rule p-charts from the decisions that deterministic guards already log: a baseline period sets each rule's centre line, each later day gets 3-sigma limits from its own volume, and `compare_versions()` pools decisions by model version. `example.py` simulates 28 days of four guard rules with a model change on day 15 that doubles one rule and lowers another.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: refund_over_limit goes outside its limits on the first day after the change (and on 4 of 14 days); the overall rejection rate never leaves its limits because the two moves cancel; pooled by version, z is +6.17 for refund_over_limit and -4.36 for missing_order_id; a 40-proposal day has limits from 0 to 0.0897 and cannot show the doubling; with no change, 37 of 5,600 rule-days (0.66 percent) fall outside the limits.

## Limitations

Rates and volumes are synthetic. Days are treated as independent and the baseline as stable; real traffic has weekly cycles and mix shifts that need stratification. All data is synthetic. Views are my own and do not represent any employer, past or present.
