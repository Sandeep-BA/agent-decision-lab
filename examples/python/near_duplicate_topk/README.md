# Near-Duplicate Chunks Crowd Out the Top-k: Deduplicate at Ingestion or Diversify at Query Time

Author: **Sandeep Belgavi**.

Original teaching example for https://aicassindra.com/blogs/ai/rag_near_duplicate_chunks_topk.html.

`example.py` retrieves from a synthetic help-desk corpus in which six FAQ pages paste the same returns paragraph, and compares plain top-k, a per-document cap, 5-word shingle deduplication at ingestion and maximal marginal relevance (MMR) at query time. It reports how many of the four facts the query needs are covered and how many top-k slots go to copies.

## Prerequisites

CPython 3.11 or newer (recorded with 3.13.5 on Windows 11). Retrieval uses TF-IDF cosine similarity as a deterministic stand-in for an embedding model; nothing is downloaded.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: plain top-5 covers 1 of 4 facts with 4 copy slots; a per-document cap changes nothing; dedup at 0.8 covers 3; MMR with lambda 0.5 covers all 4; one reworded clause gives a Jaccard of 0.75 between two copies.

## Limitations

Scores come from TF-IDF, not a neural embedding model, so ranks will differ with your model; repeat the measurement on your own index. Twelve chunks and one query. All data is synthetic. Views are my own and do not represent any employer, past or present.
