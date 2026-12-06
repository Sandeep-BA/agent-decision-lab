# Log Injection: User Input With Newlines Forges Log Entries

Author: **Sandeep Belgavi**.

Companion article: https://aicassindra.com/blogs/security/log_injection_forged_entries.html

Reproduces a forged record with the standard `logging` module, shows how LF, CR, NEL and U+2028 split records differently for different readers, and tests two defences: a reversible encoder for text logs and a JSON-lines formatter.

## Prerequisites

Python 3.11 or later. Standard library only.

## Commands

```text
python demo.py
python -m unittest discover -v
```

The `.env.example` file is a template only and is not loaded automatically. No credentials are required.

## Fixtures and expected output

With a plain formatter, one call that logs a value containing LF writes two lines, the second a well-formed forged refund record. CR, NEL and U+2028 give one line by `split("\n")` and two by `str.splitlines()`. With `log_safe` or the JSON formatter every call is exactly one record for both readers. Recorded on Python 3.13.5 on December 6, 2026.

## Limitations

Covers the standard library only. Your log shipper may split records on other characters; test it with the same inputs.

Views are my own and do not represent any employer, past or present.
