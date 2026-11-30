# One Big Agent Team or Many Small Ones: Split a Fixed Agent Budget by the Mean and the Spread

Author: **Sandeep Belgavi**.

Original teaching example, companion to *One Big Agent Team or Many Small Ones: Split a Fixed Agent Budget by the Mean and the Spread* (https://aicassindra.com/blogs/agents/parallel_agent_teams_budget_split.html).

`budget.py` evaluates the normal best-of-n model stated in arXiv 2611.09798 (section 4.1): the expected best of n samples is the mean plus the standard deviation times e(n), the expected maximum of n standard normals. It reproduces published predictions from the published inputs and ranks team sizes from pilot statistics.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: e(10) = 1.539 and e(100) = 2.508; from Table 2 of the paper, Graph Node Classification gives a predicted gain of +12.7 percent for ten teams of ten over 100 agents (the paper says +12.7), Kimi-Linear Decode -7.2 percent (paper -7.2) and Borden Source Inversion +10.4 percent (paper +10.5, inputs are rounded); a synthetic pilot ranks teams of 10 first at 75.85, then teams of 5 at 75.54; a team of ten needs a mean 9.69 points above single agents (equal spread of 10) to break even at 100 agents.

## Limitations

This is the paper's statistical model, not a reproduction of its experiments. It assumes normal, independent scores and ignores score ceilings; the pilot statistics are synthetic. No agents are run. All data is synthetic. Views are my own and do not represent any employer, past or present.
