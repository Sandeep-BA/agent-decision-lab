# embedding_negation

**Author: Sandeep Belgavi**

Companion to the guide *Embedding Search and Negation: Why Can and Cannot Rank Together* on aicassindra.com
(https://aicassindra.com/blogs/ai/embedding_search_negation.html).

`ollama_probe.py` measures how close eight rules are to their negations and to paraphrases with two local embedding models, and whether questions find the right one. `polarity.py` summarises the recorded run and answers yes, no, conflict or unknown from a stored field instead of a score.

All data is synthetic. No secrets are needed; `.env.example` holds no credentials.

Files: polarity.py, ollama_probe.py, measured_ollama.json, test_polarity.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer, standard library only. To repeat the probe: a local Ollama server (recorded on 0.40.26) with `nomic-embed-text` and `all-minilm`.

## Run

```
python polarity.py
python -m unittest -v
python ollama_probe.py my_measured.json
```

## Expected output

`expected_output.txt`: with nomic-embed-text the negation was closer than the paraphrase for 8 of 8 rules, and both filled the first two places for all 16 questions.

## Tests

Five tests: the recorded counts of both models, the overlap of the score ranges, the lookup by field, and the filter. No model is called.

## Limitations

- Eight subjects and two small models; a demonstration, not a benchmark.
- English sentences with "cannot", "not" and "never" only.
- The lookup expects exact item names; mapping customer words to names is not included.
