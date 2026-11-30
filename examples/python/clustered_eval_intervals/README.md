# Twenty Paraphrases of One Case Are Not Twenty Cases: Cluster-Aware Intervals for Eval Pass Rates

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Twenty Paraphrases of One Case Are Not Twenty Cases: Cluster-Aware Intervals for Eval Pass Rates* (https://aicassindra.com/blogs/llm/eval_clustered_cases_intervals.html).

`clustered.py` simulates eval sets where scenarios have several variants with correlated outcomes (a beta-binomial model) and compares five 95 percent intervals for the pass rate: naive normal, Wilson, cluster-robust, cluster-robust with a t value, and a cluster bootstrap. It estimates the intra-cluster correlation and the design effect, and measures interval coverage over repeated simulations.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install. `example.py` takes about 20 seconds.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: one run of 40 scenarios x 10 variants passes 0.688 with estimated rho 0.174, design effect 2.57 and about 156 effective rows; the naive interval is 0.642 to 0.733 and the cluster-robust interval 0.615 to 0.760; over 500 repetitions the naive interval covers the true mean 77.6 percent of the time against 93.8 percent for the cluster-robust one; with 10 scenarios x 40 variants the naive interval covers 47.8 percent and the t-based cluster interval 94.0 percent; with independent rows every interval covers about 95 percent.

## Limitations

Equal cluster sizes, a beta distribution of scenario difficulty and independent variants within a scenario are assumed. Coverage figures carry about one percentage point of simulation error. No model is called. All data is synthetic. Views are my own and do not represent any employer, past or present.
