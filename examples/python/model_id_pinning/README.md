# A Model Alias Can Move Under a Passing Eval: Pin Snapshot IDs and Record the Model Returned

Author: **Sandeep Belgavi**.

Original teaching example, companion to *A Model Alias Can Move Under a Passing Eval: Pin Snapshot IDs and Record the Model Returned* (https://aicassindra.com/blogs/llm/model_alias_resolved_id_pinning.html).

`example.py` reads the field each provider response uses to report the model that served it (OpenAI `model` and `system_fingerprint`, Anthropic `model`, Gemini `modelVersion`), summarises eval runs by served model, and refuses comparisons between runs served by different or mixed models. `fixtures.json` holds synthetic response bodies with placeholder model names.

## Prerequisites

CPython 3.11 or newer (recorded with 3.13.5 on Windows 11). Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json` holds the run summaries and comparison verdicts.

## Limitations

No provider is called and the model names are placeholders, not real releases. Field names follow the public SDK types; check them against the SDK version you use. All data is synthetic. Views are my own and do not represent any employer, past or present.
