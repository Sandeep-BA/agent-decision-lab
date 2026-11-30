# A Neighbor on the Same GPU Can Tell Whether Your Agent Asks Before Acting

Author: **Sandeep Belgavi**.

Original teaching example, companion to *A Neighbor on the Same GPU Can Tell Whether Your Agent Asks Before Acting* (https://aicassindra.com/blogs/llm_security/gpu_timing_leaks_agent_approval_policy.html).

`distinguish.py` takes labelled timing samples for the same task under two settings and reports the balanced accuracy of a leave-one-out nearest-class-mean classifier, a simple check of whether a configuration is distinguishable from timing on your own serving stack, motivated by arXiv 2611.16158 (PolicySniff).

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: on synthetic Gaussian timings with 2 ms noise and 200 samples per setting, balanced accuracy is 0.522 with no difference, 0.603 for a 1 ms shift, 0.68 for 2 ms and 0.847 for 4 ms.

## Limitations

Synthetic timings only exercise the code. A result near 0.5 means this simple test cannot separate the settings, not that no attack can; no GPU is used. All data is synthetic. Views are my own and do not represent any employer, past or present.
