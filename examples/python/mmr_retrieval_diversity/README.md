# mmr_retrieval_diversity

**Author: Sandeep Belgavi**

Companion to the guide *Maximal Marginal Relevance in Retrieval: What lambda Trades Away* on aicassindra.com
(https://aicassindra.com/blogs/ai/retrieval_mmr_lambda_diversity.html).

`mmr.py` implements Maximal Marginal Relevance over seven help-desk snippets with hand-made five-dimensional vectors, one axis per topic. Jenya's question in CASE-1701 asks when and how a refund for a damaged book arrives. With lambda 1.0 the top three are three wordings of "5-7 business days"; at 0.5 they cover timing, damaged returns and gift cards; at 0.3 and below an off-topic shipping snippet gets in; and a candidate pool of three (`fetch_k=3`) removes the diversity whatever lambda is.

All data is synthetic. No secrets are needed; `.env.example` holds no credentials.

Files: mmr.py, test_mmr.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer, standard library only.

## Run

```
python mmr.py
python -m unittest -v
```

## Expected output

See `expected_output.txt`: picks and topics covered for six lambda values, the small-pool case, and the score trace for lambda 0.5.

## Tests

Seven tests: lambda 1.0 equals similarity ranking, lambda 0.5 covers three topics, low lambda admits the off-topic snippet, small fetch_k, first pick, the score formula and input validation.

## Limitations

- The vectors are synthetic and far cleaner than real embeddings; the lambda values that work here are not a recommendation for your corpus.
- Cosine similarity only. Score normalisation, re-rankers and the defaults of specific vector stores are not covered.
- The topic coverage measure (axis weight >= 0.5) exists only because the axes are hand-labelled.
