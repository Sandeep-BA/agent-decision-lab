# Count Tokens With the Target Tokenizer: Character Ratios and Other Encodings Drift by Language and Format

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Count Tokens With the Target Tokenizer: Character Ratios and Other Encodings Drift by Language and Format* (https://aicassindra.com/blogs/llm/token_counts_differ_by_tokenizer.html).

`fixtures.json` holds eight synthetic help-desk texts (English, JSON, identifiers, Python, Hindi, Kannada, a Markdown table, base64). `example.py --measure` counts them with the `r50k_base`, `cl100k_base` and `o200k_base` encodings; the default run compares a characters-divided-by-four estimate and the other encodings with `o200k_base`, and checks three budget cases with a fits-in-window guard.

## Prerequisites

CPython 3.11 or newer. The offline example and tests use the standard library and `recorded_counts.json`. Re-measuring needs `pip install -r requirements-measure.txt` (tiktoken 0.13.0, which downloads its encoding files on first use).

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
python example.py --measure > recorded_counts.json   # optional, needs tiktoken
```

## Expected output

`expected.json`: chars/4 is within 10% for English and code and 26% to 66% low for JSON, tables, identifiers, base64 and Indic text; `cl100k_base` counts the Kannada reply 335% higher than `o200k_base`; 64 Kannada replies fit an 8,192-token window with 1,024 reserved only without a margin, and the chars/4 estimate says they fit with a 10% margin when they do not.

## Limitations

One short sample per kind; a demonstration of direction and size, not corpus averages. Anthropic and Gemini tokenizers were not measured. All data is synthetic. Views are my own and do not represent any employer, past or present.
