# OpenAI Performance Factory, 19 November 2026: Close a Regression Task When the Metric Recovers, Not When the Fix Merges

Author: **Sandeep Belgavi**.

Original teaching example, companion to *OpenAI Performance Factory, 19 November 2026: Close a Regression Task When the Metric Recovers, Not When the Fix Merges* (https://aicassindra.com/blogs/agents/regression_task_closes_on_measured_recovery.html).

`model.py` generates 40 synthetic latency regressions on a search service at Belgavi's Book Store. Each fix recovers nearly all of its regression, part of it or none. Policy `close_on_merge` resolves every task when its fix merges. Policy `measured` waits for the deploy plus an observation window, compares the metric with the baseline from before the regression, resolves the task at 90 percent recovery or more, resolves it and opens a follow-up between 30 and 90 percent, sends it back to investigation below 30 percent, and keeps it open when the baseline has expired. Shorter windows add more measurement noise. `example.py` runs seven presets. The same model runs in the browser lab *Regression task closure: merged fix versus measured recovery* on aicassindra.com.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install. No metrics system, repository or credentials are needed.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: closing at merge resolves all 40 tasks, 16 of them while still regressed (147.3 percentage points of slowdown hidden). Measuring after a 24-hour window resolves 19, opens 17 follow-ups, sends 4 back to investigation and closes none while regressed; noise misjudges 5 tasks, all in the cautious direction. A 2-hour window closes 2 tasks that are still regressed. Keeping metrics for only 96 hours leaves 14 tasks unverifiable; deploys that take about 72 hours leave 12.

## Limitations

Recovery is one number per task with uniform noise; real metrics are distributions with seasonality, and overlapping changes share them. There is no agent in the model, only the closure rule. All data is synthetic. Views are my own and do not represent any employer, past or present.
