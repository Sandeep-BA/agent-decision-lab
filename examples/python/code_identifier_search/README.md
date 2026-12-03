# Code Identifier Search: Tokenization Decides What an Agent Can Find

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Coding Agents Miss Code When the Search Index Cannot Split camelCase* (https://aicassindra.com/blogs/ai/code_search_identifier_tokenization.html) and the lab *Code search tokenization: camelCase, snake_case and dual indexing* (https://aicassindra.com/labs/llm/code_identifier_tokenization.html).

Two parts. The probe indexes four synthetic snippets in SQLite FTS5 four ways (default `unicode61`, underscore kept inside tokens, identifiers split, original plus split) and runs six phrase queries. The model is a port of the lab's simplified tokenizer over eight snippets, reporting recall and precision against a list of relevant snippets for each lab preset.

## Prerequisites

CPython 3.11 or newer with an SQLite build that includes FTS5 (the python.org Windows and macOS builds do; recorded with SQLite 3.49.1). Standard library only.

## Commands

From this directory:

```text
python example.py           # probe results and lab-model results as JSON
python example.py --write   # refresh expected.json
python -m unittest -v test_example.py
```

## Expected output

Probe: with the default tokenizer, `refund` finds only notes.md and `gift card` finds nothing; keeping underscores inside tokens makes `case` find nothing; splitting only loses the exact lowercase `issuerefund`; indexing both forms and querying both finds every expected file. Model: query `refund` on raw tokens finds 3 of 6 relevant snippets (50%), split finds 6 of 6; `http client` finds 1 of 2 until acronyms are split.

## Limitations

Four and eight snippets stand in for a repository. The lab model is a simplified tokenizer with a token-count score, not BM25. FTS5 behaviour can differ between SQLite versions; rerun the probe on yours. All data is synthetic. Views are my own and do not represent any employer, past or present.

## Configuration

`.env.example` documents the settings; this example needs none.
