# Picking the Best of Twenty Prompts on One Eval Set Overstates Its Score: Hold Out a Split and Measure the Gap

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Picking the Best of Twenty Prompts on One Eval Set Overstates Its Score: Hold Out a Split and Measure the Gap* (https://aicassindra.com/blogs/llm/prompt_selection_holdout_gap.html).

`holdout.py` simulates choosing the best of several prompt variants on one eval set and then measuring it on a held-out split. It reports the reported (tuning) score, the held-out score and how often a truly better variant was picked, plus Wilson intervals, held-out sizing and the inflation from reusing the held-out set.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install. `example.py` takes about 20 seconds.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: with 20 equally good variants (true pass rate 0.70) and 100 tuning cases, the winner reports 0.7833 on average while its held-out score is 0.7002; the order-statistics estimate of the bias is 0.0856; with one variant truly at 0.75 it is picked 22.9 percent of the time with 100 tuning cases and 62 percent with 400; about 323 held-out cases give a 95 percent half-width near 0.05; reusing one held-out set for ten rounds of 20 new variants inflates the best score by 0.0703.

## Limitations

Cases are independent Bernoulli draws; real eval cases are correlated and of mixed difficulty, which changes the size of the bias but not its direction. No model is called. All data is synthetic. Views are my own and do not represent any employer, past or present.
