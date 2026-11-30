# repr Hid the Token but the Trace Did Not: ADK Python Spans Exported OAuth Secrets Until the 13 November Fix

Author: **Sandeep Belgavi**.

Original teaching example, companion to *repr Hid the Token but the Trace Did Not: ADK Python Spans Exported OAuth Secrets Until the 13 November Fix* (https://aicassindra.com/blogs/observability/adk_trace_spans_credential_masking.html).

`masking.py` mirrors the shape of google/adk-python issue 7311 with dataclasses: a field hidden with `field(repr=False)` is still returned by `dataclasses.asdict()`, so a naive "dict then JSON" serializer exports it into a span attribute. A masking serializer masks by credential type while the live objects are visible and by key name for plain dictionaries. An in-memory exporter stands in for an OpenTelemetry exporter, and a scanner searches exported span JSON for secret-named keys. Canary secrets are generated at run time.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: `repr()` shows no canary; the naive serializer exports all three credential secrets and a token inside a plain-dictionary tool response; the masking serializer exports none and keeps an ordinary `token_count` key; the scanner finds four stored secrets in the naive export and none in the masked one.

## Limitations

Not ADK and not pydantic; it shows the mechanism with the standard library. The ADK measurements in the companion article were made separately against google-adk 2.14.1. All data is synthetic. Views are my own and do not represent any employer, past or present.
