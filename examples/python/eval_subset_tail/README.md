# A Small Eval Subset Is Usually Close and Sometimes Far Off: Measure the Tail Before Trusting It

Author: **Sandeep Belgavi**.

Original teaching example, companion to *A Small Eval Subset Is Usually Close and Sometimes Far Off: Measure the Tail Before Trusting It* (https://aicassindra.com/blogs/agents/agent_eval_subset_tail_risk.html).

`example.py` simulates a 600-case benchmark with per-case difficulty and five models once with fixed seeds, then draws 10,000 random 40-case subsets, 10,000 difficulty-stratified subsets and 1,000 probe-matched subsets (a pool of 200 cases, 20 candidates, three probe models, in the spirit of arXiv 2611.00883) and reports error percentiles and ranking flips, plus a subset-size sweep.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: random subsets have a median miss of 4 points, a 99th percentile of 16.5 and a worst case of 28.5; 15.0 percent miss by more than 10 points (7.6 percent when stratified); probe matching cuts the worst case to 18.5; about a quarter of subsets of every kind fail to rank the 6.2-point better model first.

## Limitations

Invented data and a simple outcome model; this is not BestRand's code and does not reproduce the paper's results. All data is synthetic. Views are my own and do not represent any employer, past or present.
