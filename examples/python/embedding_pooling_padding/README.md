# Stop Padding Tokens From Distorting Batched Sentence Embedding Pooling

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Stop Padding Tokens From Distorting Batched Sentence Embedding Pooling* (https://aicassindra.com/blogs/ai/embedding_pooling_padding_mask.html).

`model.py` pools synthetic token vectors (six topic dimensions) for a short query embedded alone and in a batch with a longer partner text, under six pooling rules and both padding sides, and scores four help-desk documents. The same model runs in the browser lab at https://aicassindra.com/labs/llm/embedding_pooling_padding.html.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`. Unmasked mean pooling with 8 pad positions gives a query vector with cosine 0.768123 to its unpadded self, and the top document changes from `returns` to `tracking`. Masked mean and mask-aware first/last-token pooling are batch invariant on 300 random settings. Last-position pooling breaks with right padding only; first-position pooling breaks with left padding only.

## Limitations

Synthetic, non-contextual six-dimensional vectors, not a trained encoder; the size of the error is illustrative. Real encoders differ in what pad positions hold. All data is synthetic. Views are my own and do not represent any employer, past or present.
