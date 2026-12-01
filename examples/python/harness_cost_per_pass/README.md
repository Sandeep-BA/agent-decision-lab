# Choose an Agent Harness per Model by Cost per Pass, Then Check the Winner Survives Task Resampling

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Choose an Agent Harness per Model by Cost per Pass, Then Check the Winner Survives Task Resampling* (https://aicassindra.com/blogs/agents/harness_model_pair_cost_per_pass.html).

`harness.py` applies the metric definitions and best-value rule published with FrontierHarness Eval v1.1 (17 November 2026) to invented trials: three harnesses, two models, 40 tasks, four attempts. It computes average cost per task, pass rate, cost per pass and the share of cost spent on failed attempts, picks the best-value harness and bootstraps the tasks 2,000 times.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`. With model_a, h_lean wins on every measure and in 100 percent of bootstrap draws. With model_b, h_lean is the rule's choice, but h_loop passes 5.6 points more often at 31.6 percent more per pass, and the bootstrap splits 53.6 to 44.7 percent between them.

## Limitations

Pass probabilities and costs are invented; nothing here describes a real harness, model or the study's data. All data is synthetic. Views are my own and do not represent any employer, past or present.
