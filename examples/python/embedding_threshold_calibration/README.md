# Similarity Thresholds Do Not Transfer Between Embedding Models: Calibrate on Labeled Pairs

Author: **Sandeep Belgavi**.

Companion article: https://aicassindra.com/blogs/llm/embedding_similarity_threshold_calibration.html

24 synthetic help-desk sentence pairs (12 same request, 12 related but different), cosine scores recorded from two local embedding models, and the calibration code that chooses a threshold from error costs. `live.py` re-embeds the pairs with a local Ollama server if you have one.

## Prerequisites

Python 3.11 or later. Standard library only. For `live.py`: Ollama with `nomic-embed-text` and `all-minilm` pulled; the recorded run used Ollama 0.40.18.

## Commands

```text
python demo.py
python -m unittest discover -v
python live.py   # optional, needs OLLAMA_HOST or a local Ollama on port 11434
```

The `.env.example` file is a template only and is not loaded automatically. No credentials are required.

## Fixtures and expected output

From the recorded scores: nomic-embed-text same-request pairs 0.852 to 0.971 and different-request pairs 0.664 to 0.890; all-minilm 0.635 to 0.905 and 0.220 to 0.753. Applying the all-minilm threshold 0.635 to nomic-embed-text matches all 24 pairs (precision 0.50); applying 0.852 to all-minilm finds 2 of 12 duplicates. The calibrated nomic-embed-text threshold with ties broken upward is 0.893. Scores were recorded on December 6, 2026 in `recorded-scores.json`.

## Limitations

A tiny synthetic set: it demonstrates the scale problem, not the quality of either model. Your scores will differ with other model builds, prefixes and preprocessing.

Views are my own and do not represent any employer, past or present.
