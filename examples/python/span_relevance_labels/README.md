# Rechunking Silently Breaks a Retrieval Eval: Label Relevant Character Spans, Not Chunk IDs

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Rechunking Silently Breaks a Retrieval Eval: Label Relevant Character Spans, Not Chunk IDs* (https://aicassindra.com/blogs/ai-data/retrieval_eval_labels_survive_rechunking.html).

`spans.py` holds three synthetic store-policy documents and eight questions, stores each answer as a character span, chunks the corpus four ways, retrieves with a deterministic keyword scorer, and scores the hit rate at 3 by frozen chunk ids (labels built on the first chunking) and by spans (full containment and half overlap).

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: on the chunking the labels were built with, ids and spans agree (7 of 8). After rechunking to 200 characters with 40 overlap, frozen ids report 3 of 8 against 5 of 8 by span containment, including a false hit and a false miss; at 120 characters containment gives 2 of 8 and half overlap 8 of 8, so the relevance rule must be chosen deliberately.

## Limitations

A keyword retriever and eight questions show the labelling problem, not retrieval quality. All data is synthetic. Views are my own and do not represent any employer, past or present.
