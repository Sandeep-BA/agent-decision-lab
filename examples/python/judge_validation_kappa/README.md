# A Judge That Agrees With Reviewers 94 Percent of the Time Can Still Miss Most Failures: Validate With Kappa and Per-Class Recall

Author: **Sandeep Belgavi**.

Original teaching example, companion to *A Judge That Agrees With Reviewers 94 Percent of the Time Can Still Miss Most Failures: Validate With Kappa and Per-Class Recall* (https://aicassindra.com/blogs/llm/llm_judge_validation_kappa_minority_class.html).

`validate.py` compares an LLM judge with reviewer labels: confusion matrix with `fail` as the positive class, agreement, Cohen kappa, recall and precision on failures, Wilson score intervals, the number of labelled failures needed to bound recall, and a `decide` rule that requires the recall lower bound and kappa to clear a bar. `example.py` scores three synthetic judges against 500 labels (40 failures) and an enriched sample of 120 failures and 120 passes.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: an always-pass judge has 0.92 agreement and kappa 0; a lenient judge has 0.94 agreement, kappa 0.456 and failure recall 0.35 (0.22 to 0.51); a careful judge has recall 0.85 (0.71 to 0.93) and still fails the 0.8 lower-bound rule; 49 failures (about 613 random cases at 8 percent) bound recall near 0.85 to plus or minus 0.10; enriched-sample precision of 0.96 falls to 0.69 at 8 percent prevalence.

## Limitations

Counts are synthetic. No model is called; plug in your own frozen labels and judge outputs. All data is synthetic. Views are my own and do not represent any employer, past or present.
