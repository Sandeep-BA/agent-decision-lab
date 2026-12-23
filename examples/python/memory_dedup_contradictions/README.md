# memory_dedup_contradictions

**Author: Sandeep Belgavi**

Companion to the guide *Agent Memory Deduplication Merges Facts That Changed* on aicassindra.com
(https://aicassindra.com/blogs/llm/agent_memory_similarity_dedup_contradictions.html).

`measure.py` scores 24 pairs of synthetic memory facts (12 restatements, 12 changed values) with two local embedding models (nomic-embed-text also with its `clustering:` task prefix) and shows what a similarity threshold for deduplication does with them. `embeddings.json` holds the vectors of the recorded run (rounded to six decimals), so the measurement and the tests run offline. `slots.py` is the alternative: facts as subject, attribute and value, where a new value supersedes the old one and keeps it in history.

Files: pairs.py, measure.py, slots.py, test_dedup.py, embeddings.json, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer, standard library only; recorded with Python 3.13 on Windows 11. `--live` re-embeds through a local Ollama server (recorded with Ollama 0.40.18, nomic-embed-text and all-minilm).

## Run

```
python measure.py
python slots.py
python -m unittest -v
export OLLAMA_URL=http://127.0.0.1:11434
python measure.py --live
```

## Expected output

```
nomic-embed-text restated min 0.874 changed max 0.992 changed above lowest restated: 11 of 12
  threshold 0.80: changed facts merged 12 of 12, restated facts kept apart 0 of 12
  threshold 0.85: changed facts merged 11 of 12, restated facts kept apart 0 of 12
  threshold 0.90: changed facts merged 11 of 12, restated facts kept apart 2 of 12
  threshold 0.95: changed facts merged 4 of 12, restated facts kept apart 6 of 12
   0.992 changed Geetha opened CASE-9531 about a late delivery. | Geetha opened CASE-9513 about a late delivery.
   0.989 same    Tanishka lives at 14 Lake Road. | Tanishka resides at 14 Lake Road.
   0.986 changed Dinky orders five copies for the reading club each month. | Dinky orders fifteen copies for the reading club each month.
   0.981 same    Jenya reads mystery novels. | Jenya enjoys mystery novels.
all-minilm restated min 0.800 changed max 0.983 changed above lowest restated: 11 of 12
  threshold 0.80: changed facts merged 11 of 12, restated facts kept apart 0 of 12
  threshold 0.85: changed facts merged 9 of 12, restated facts kept apart 1 of 12
  threshold 0.90: changed facts merged 6 of 12, restated facts kept apart 3 of 12
  threshold 0.95: changed facts merged 4 of 12, restated facts kept apart 9 of 12
   0.983 changed Geetha opened CASE-9531 about a late delivery. | Geetha opened CASE-9513 about a late delivery.
   0.971 changed Hansini is allowed a return window of 30 days. | Hansini is allowed a return window of 60 days.
   0.966 changed Jenya wants paperback editions only. | Jenya wants hardcover editions only.
   0.963 same    Tanishka pays with a store credit balance. | Tanishka uses the store credit balance to pay.
nomic-embed-text, clustering prefix restated min 0.923 changed max 0.998 changed above lowest restated: 11 of 12
  threshold 0.80: changed facts merged 12 of 12, restated facts kept apart 0 of 12
  threshold 0.85: changed facts merged 12 of 12, restated facts kept apart 0 of 12
  threshold 0.90: changed facts merged 12 of 12, restated facts kept apart 0 of 12
  threshold 0.95: changed facts merged 11 of 12, restated facts kept apart 1 of 12
   0.998 changed Dinky orders five copies for the reading club each month. | Dinky orders fifteen copies for the reading club each month.
   0.997 changed Geetha opened CASE-9531 about a late delivery. | Geetha opened CASE-9513 about a late delivery.
   0.996 same    Tanishka lives at 14 Lake Road. | Tanishka resides at 14 Lake Road.
   0.994 changed Hansini is allowed a return window of 30 days. | Hansini is allowed a return window of 60 days.
same     {'restated': 12}
changed  {'stored': 1, 'superseded': 11}
facts lost: 0
```

## Tests

Eight tests: 12 pairs of each kind, no threshold separating the two kinds for any variant, the recorded threshold tables of all three variants, the case-number swap scoring highest, slots for every sentence, restated facts stored once and changed facts superseded, case numbers as different subjects, and history with the period of the old value.

## Limitations

- 24 English sentences written for this example; other models, languages and phrasings give other scores.
- `--live` overwrites `embeddings.json`; the numbers can change with another model build.
- The slots in `slots.py` are written by hand. Extracting them from text is a model step that is not measured here and can be wrong.
