# The Same Tool Result Costs Different Tokens as JSON, CSV or Key-Value Lines: Measure Before You Choose a Format

Author: **Sandeep Belgavi**.

Original teaching example, companion to *The Same Tool Result Costs Different Tokens as JSON, CSV or Key-Value Lines: Measure Before You Choose a Format* (https://aicassindra.com/blogs/agents/tool_result_serialization_tokens.html).

`formats.py` serialises the same deterministic Belgavi's Book Store order rows six ways (pretty JSON, compact JSON, short-key JSON with a legend, columnar JSON, CSV, key-value lines), counts tokens with tiktoken encodings `o200k_base` and `cl100k_base`, and parses every format back with a plain parser to report which fields change.

## Prerequisites

CPython 3.11 or newer and the pinned `tiktoken` (the encoding files download on first use). No credentials are needed; `.env.example` lists the only optional setting, if any.

## Commands

From this directory:

```text
python -m pip install -r requirements.txt
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`, o200k_base tokens for 100 rows: pretty JSON 15,908; compact JSON 10,654 (67.0%); short keys 10,392 (65.3%); columnar 8,802 (55.3%); CSV 7,298 (45.9%); key-value lines 10,262 (64.5%). For one row short keys cost 121 tokens against 86 for compact JSON because of the legend. A plain CSV round trip changes `total`, `items` and `gift` on every row and `customer_note` on 37 of 100.

## Limitations

Counts are for two tiktoken encodings over the raw text only; providers add their own framing and other model families use other tokenizers. No model is called, so nothing here measures how accurately a model reads each format. All data is synthetic. Views are my own and do not represent any employer, past or present.
