# Embedding Models Drop Text Past Their Token Limit: Measure Chunks Before Indexing

Author: **Sandeep Belgavi**.

Companion article: https://aicassindra.com/blogs/llm/embedding_input_truncation_chunks.html

A chunk-coverage calculator that shows which tokens never reach a vector, and a probe that detects truncation in a local Ollama embedding endpoint by embedding two texts that differ only after the limit.

## Prerequisites

Python 3.11 or later. Standard library only; `requirements.txt` is intentionally empty of third-party packages. The optional live probe needs a local Ollama server with `all-minilm` and `nomic-embed-text` pulled.

## Commands

```text
python demo.py
python -m unittest discover -v
# optional, against a local server:
OLLAMA_URL=http://localhost:11434 python probe_ollama.py
```

The `.env.example` file is a template only and is not loaded automatically. No credentials are required.

## Fixtures and expected output

The offline tests assert the article example: 1,400 tokens, 400-token chunks with 50 overlap, a 256 limit with 2 special and 8 prefix tokens leaves 246 usable tokens, 416 tokens (29.7 percent) uncovered and facts at 300 and 1,010 unreachable; 240-token chunks with 40 overlap cover everything. `recorded-output.json` holds the probe results from Ollama 0.40.18 on December 5, 2026; the tests check that the recorded token counts cap at 256 and 2,048 exactly where the cosine becomes 1.0 and `truncate: false` fails.

## Limitations

Declared token positions in the calculator. The recorded probe is one machine and one runtime version; other runtimes cut at different lengths. The live probe does not run in the tests.

Views are my own and do not represent any employer, past or present.
