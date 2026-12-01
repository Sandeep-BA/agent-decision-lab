# A Reasoning Model Can Spend the Whole Output Budget Before It Answers: Size max_output_tokens From Measurements and Handle Incomplete Responses

Author: **Sandeep Belgavi**.

Original teaching example, companion to *A Reasoning Model Can Spend the Whole Output Budget Before It Answers: Size max_output_tokens From Measurements and Handle Incomplete Responses* (https://aicassindra.com/blogs/llm/reasoning_output_budget_incomplete_responses.html).

`budget.py` draws synthetic reasoning-token counts for three request classes (600 requests, plus a separate calibration sample), simulates responses under several `max_output_tokens` caps and classifies each as an answer, a response cut before any answer, or one cut mid-answer. No provider is called; the response shape follows the OpenAI reasoning guide as archived on 18 November 2026.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`. A fixed 2,000 cap cuts 278 responses before any answer and 15 mid-answer, and 70.5 percent of its billed output is spent on cut responses. Calibrated per-class caps (1,000, 5,500 and 24,100) leave 1.8 percent incomplete. A fixed 25,000 cap and the per-class caps bill almost the same total, because a cap costs nothing on requests that finish under it.

## Limitations

Assumes reasoning length does not depend on the cap. Token counts are synthetic, not measurements of any model. All data is synthetic. Views are my own and do not represent any employer, past or present.
