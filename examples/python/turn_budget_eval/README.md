# Evaluate Agents at the Turn Limit They Will Run With: Pass@T and Why RL Gains Shrink Under Tight Budgets

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Evaluate Agents at the Turn Limit They Will Run With: Pass@T and Why RL Gains Shrink Under Tight Budgets* (https://aicassindra.com/blogs/agents/agent_eval_turn_budget_pass_at_t.html).

`example.py` simulates two synthetic agent variants on 200 invented tasks (one makes fewer mistakes, the other recovers faster), records turns per run once, and reports Pass@(K,T) for K of 1 and 8 at 25, 50, 75 and 100 percent of a 20-turn limit and at the production limit of 6, with Wilson intervals, per-task discordant counts and an exact sign test.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: at 20 turns the faster-recovering variant wins 98.5% to 92.5% (sign test p 0.0075); at the production limit of 6 the order flips, 45.5% to 39.0%, without significance (p 0.136).

## Limitations

A simulation with invented parameters, not a model run; it shows the evaluation shape, not the paper's results. All data is synthetic. Views are my own and do not represent any employer, past or present.
