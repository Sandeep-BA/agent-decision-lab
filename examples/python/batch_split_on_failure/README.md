# batch_split_on_failure

**Author: Sandeep Belgavi**

Companion to the guide *Batch Several Cases Into One Model Call Only When Every Answer Maps Back* on
aicassindra.com (https://aicassindra.com/blogs/system_design/agent_batched_cases_split_on_failure.html) and to
the interactive lab *Batched model calls: split on failure and item mapping*.

Sixteen synthetic Belgavi's Book Store help-desk cases (CASE-5101 to CASE-5116, customers Jenya, Tanishka,
Geetha, Dinky and Hansini) are labelled through a fake model that has two deterministic faults: CASE-5111 makes
any call containing it fail with a content error, and CASE-5107 is left out of the reply whenever it shares a call.

- `batching.py`: `match_answers` (id matching that rejects unknown and duplicate ids), `run` (error-aware
  bisection or per-case splitting with a depth cap and a review queue), the naive retry-whole/position design,
  grouping by customer, and `evaluate`, which counts calls, tokens, correct answers and cross-customer exposures.
- `demo.py`: prints the comparison in the guide. `expected_output.json` is its output.
- `test_batching.py`: pins the guide's numbers and checks the edge cases.

## Prerequisites

Python 3.11 or newer, standard library only. Tested with Python 3.13. No model provider is called.

## Run

```
python demo.py
python -m unittest -v
```

| Design | Calls | Tokens | Correct | Misattributed | Healthy lost |
| --- | --- | --- | --- | --- | --- |
| 8 per call, retry whole, by position | 3 | 6,240 | 6 | 1 | 8 |
| 8 per call, bisect, by id | 9 | 12,160 | 15 | 0 | 0 |
| 8 per call, per case after failure, by id | 11 | 12,800 | 15 | 0 | 0 |
| 1 per call, retry once | 17 | 16,320 | 15 | 0 | 0 |
| 8 per call, one customer per call, bisect | 10 | 11,680 | 15 | 0 | 0 |

## Limitations

- Faults are deterministic; real content failures and omissions are intermittent and model-dependent.
- Token figures are constants (800 per call plus 160 per case), not measurements.
- Transport errors (timeouts, rate limits) are not modelled; retry those whole, with back-off, before splitting.
- Answer quality as more cases share a prompt is not modelled. Measure it on labelled cases first.
