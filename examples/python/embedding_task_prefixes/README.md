# Embedding Models Trained With Task Prefixes Need Them on Both Queries and Documents

Author: **Sandeep Belgavi**.

Companion article: https://aicassindra.com/blogs/llm/embedding_query_document_prefixes.html

A synthetic help-desk corpus, questions with known answers, an evaluation that compares prefix configurations and half-migrated indexes, and a recipe check that refuses to query an index built with a different recipe.

## Prerequisites

Python 3.11 or later. Standard library only; `requirements.txt` is intentionally empty of third-party packages. The optional live run needs a local Ollama server with `nomic-embed-text` pulled.

## Commands

```text
python demo.py
python -m unittest discover -v
# optional, against a local server:
OLLAMA_URL=http://localhost:11434 python evaluate.py
```

The `.env.example` file is a template only and is not loaded automatically. No credentials are required.

## Fixtures and expected output

`corpus.py` holds 12 passages, 12 distractors and 12 questions. `recorded-output.json` holds the results from Ollama 0.40.18 with nomic-embed-text (digest 0a109f422b47) on December 5, 2026: hit at 1, MRR and ranks per configuration, and the score shift between prefixed and unprefixed passages. The tests recompute hit at 1 and MRR from the recorded ranks and test the recipe check.

## Limitations

Twelve questions are far too few to rank configurations; the recorded results show a mechanism, not a model benchmark. Ollama may serve different weights under the same model name later; record the digest.

Views are my own and do not represent any employer, past or present.
