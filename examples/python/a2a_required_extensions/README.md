# a2a-python 1.4.0 Can Reject Requests That Skip a Required Extension

Author: **Sandeep Belgavi**.

Original teaching example, companion to *a2a-python 1.4.0 Can Reject Requests That Skip a Required Extension* (https://aicassindra.com/blogs/a2a/a2a_python_1_4_required_extensions.html).

`example.py` builds an agent card for a book-store returns desk with one required extension (`https://example.com/ext/return-window/v1`), a `DefaultRequestHandlerV2` with an in-memory task store, and an executor that records whether it ran. It sends the same message with no declared extension, the exact URI and the URI with a trailing slash, under three handler settings: option not set, `validate_required_extensions=False` and `=True`. Declared extensions are passed in the server call context, where the HTTP transports put the parsed `A2A-Extensions` header. `missing_required` is a standard-library check with the same exact-URI rule for servers still on 1.3.x.

## Prerequisites

CPython 3.11 or newer (recorded with 3.13.5 on Windows x64). For the SDK runs, one of the pinned environments: `requirements-1.3.1.txt` or `requirements-1.4.0.txt`. The `missing_required` tests need only the standard library.

## Commands

From this directory, for each version you want to check:

```text
python -m venv .venv-140
.venv-140/bin/pip install -r requirements-1.4.0.txt   # Windows: .venv-140\Scripts\pip
.venv-140/bin/python example.py
.venv-140/bin/python -m unittest -v test_example.py
```

Repeat with `requirements-1.3.1.txt` in a second environment. `python example.py --write` refreshes `expected-<version>.json` for the installed SDK.

## Expected output

a2a-sdk 1.3.1 has no option: the constructor rejects the keyword, and every request reaches the executor. With 1.4.0 the option is off by default, so the same three requests still run the executor; with `validate_required_extensions=True`, a request with no declared extension and one with a trailing slash are rejected with `ExtensionSupportRequiredError` before the executor runs, and only the exact URI gets through.

## Limitations

In process only: the HTTP header parsing is not exercised, and streaming requests are not sent. The `AgentInterface` URL in the card is a placeholder that is never contacted. Results are for the two pinned dependency sets on one host. Views are my own and do not represent any employer, past or present.

## Configuration

`.env.example` documents that the example needs no settings or secrets.
