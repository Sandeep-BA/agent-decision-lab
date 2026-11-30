# A Prompt Injection Guard That Flags Any Chunk Flags Most Long Contracts: Measure Document-Level False Positives First

Author: **Sandeep Belgavi**.

Original teaching example, companion to *A Prompt Injection Guard That Flags Any Chunk Flags Most Long Contracts: Measure Document-Level False Positives First* (https://aicassindra.com/blogs/llm_security/prompt_injection_guard_document_false_positives.html).

`model.py` is the rule model behind the interactive lab: a seeded generator makes benign documents of varied length and injected copies with a 60-token payload; chunks are scored (benign scores from a fixed distribution, payload scores shrinking with the payload share of the chunk); a document is flagged when at least k chunks reach the threshold; an optional second stage re-checks flagged documents at a fixed recall and false positive rate. It reports document false positives, apparent recall, how often the payload chunk itself fired and second-stage calls.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: with 512-token chunks and the any-chunk rule, 7.93 percent of benign chunks fire and 65.67 percent of benign documents are flagged; 60 percent of injected documents are flagged but the payload chunk fired in only 3.33 percent; 2,048-token chunks give 28 percent with a lower payload score; a second stage brings false positives to 0.33 percent after 233 calls.

## Limitations

Synthetic scores and documents; the shape follows arXiv 2611.08834, the numbers do not. Real benign chunk scores are correlated. All data is synthetic. Views are my own and do not represent any employer, past or present.
