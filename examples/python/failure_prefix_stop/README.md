# Stop a Failing Agent Run Early From Its First Steps: Readable Failure Patterns and a Precision Threshold

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Stop a Failing Agent Run Early From Its First Steps: Readable Failure Patterns and a Precision Threshold* (https://aicassindra.com/blogs/agents/agent_early_termination_failure_prefixes.html).

`model.py` mines closed ordered subsequences (length 1 to 3) from K-step prefixes of labelled synthetic traces, keeps failure-predictive patterns, and stops test runs whose coverage reaches a threshold, with token savings under an input-replay cost model; the interactive lab runs a JavaScript port of the same rules. `example.py` prints every preset and a threshold curve.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
python gen_fixtures.py   # regenerates fixtures.json deterministically
```

## Expected output

`expected.json`: at K=5 and threshold 0.15, 5 runs stopped, all failures, 39.5% of test tokens saved; at 0.10, 5 successful runs killed; at K=3, precision 0.545; the library stops nothing on an agent that fails differently.

## Limitations

A small reimplementation of the idea in arXiv 2611.04142, not the authors' code: enumeration instead of BIDE+, and a coverage formula chosen here because the paper's main text does not give one. Invented traces and costs. All data is synthetic. Views are my own and do not represent any employer, past or present.
