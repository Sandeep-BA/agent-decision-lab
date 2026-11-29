# Temperature 0 Is Not Reproducible: Reduction Order, Batch Size and Near-Tie Tokens

Author: **Sandeep Belgavi**.

Original teaching example for https://aicassindra.com/blogs/llm/temperature_zero_reduction_order_nondeterminism.html.

`example.py` sums the same float32 products in 1, 2, 4, ... 64 partial sums, the way a split reduction in a kernel does, and shows that each order gives a different float32 logit. It then builds 2,000 synthetic pairs of candidate tokens whose true margin is tiny and counts how often the larger logit changes between one sequential sum and an eight-way split.

## Prerequisites

CPython 3.11 or newer and `pip install -r requirements.txt` (numpy 2.4.4). CPU only; no model and no GPU.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json` was recorded with numpy 2.4.4 on CPython 3.13.5: 7 distinct float32 values for one dot product, spread 1.46e-6; 634, 111, 10 and 0 flips out of 2,000 for margin scales 1e-8, 1e-7, 1e-6 and 1e-5.

## Limitations

The pairs are constructed near-ties, not tokens from a language model, so the flip counts are not an estimate of how often a real model changes its output. Real kernels also differ in accumulation precision and tiling. All data is synthetic. Views are my own and do not represent any employer, past or present.
