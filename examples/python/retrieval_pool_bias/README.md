# Why Unjudged Documents Can Make a Better Retriever Look Worse

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Why Unjudged Documents Can Make a Better Retriever Look Worse* (https://aicassindra.com/blogs/ai/retrieval_eval_unjudged_pool_bias.html) and the lab *Retrieval eval pooling: judged depth and unjudged documents* (https://aicassindra.com/labs/llm/retrieval_unjudged_pool_bias.html).

`example.py` builds synthetic rankings for a current retriever A and a candidate B over a help-desk knowledge base, judges only the documents in the pool (top D of A, or of A and B), and scores precision at 10 with unjudged documents treated as not relevant or removed first (condensed list). It also exports `judged_at_k` and `precision_at_k`, which work on ordinary `run` and `qrels` dictionaries, so you can apply the coverage check to your own run files. The rankings come from the same integer generator as the lab's JavaScript, and both produce identical numbers.

## Prerequisites

CPython 3.11 or newer (recorded with 3.13.5). Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py                  # metrics for every scenario in fixtures.json
python example.py --rows oldpool   # one JSON line per query
python example.py --write          # refresh expected.json
python -m unittest -v test_example.py
```

## Expected output

With 50 queries, 8 relevant documents per query and judgments from A's top 10 only: true precision at 10 is 29.0% for A and 36.6% for B, but B measures 13.4% with a judged share of 13.4%, and 18 queries reverse order. Condensed scoring measures B at 23.4% (8 reversed queries). Judging the top 10 of both systems restores 36.6% with 100% coverage. Judging only the top 3 of both gives 11.6% and 12.0%.

## Limitations

Relevance is binary and every judged document is judged correctly. The two systems never share a non-relevant document and every query has the same number of relevant documents. The model shows the direction of the bias, not its size on any real collection. All data is synthetic. Views are my own and do not represent any employer, past or present.

## Configuration

`.env.example` documents that the offline example needs no settings or secrets.
