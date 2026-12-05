# Anthropic Python SDK 2.17 Matches Loopback Hosts Exactly Instead of by Prefix

Author: **Sandeep Belgavi**.

Companion article: https://aicassindra.com/blogs/llm/anthropic_python_sdk_2_17_loopback_host_check.html

A standalone parsed-host check for cleartext loopback URLs, a table of URLs that defeat prefix checks, and the recorded results of calling the SDK check in 2.16.0 and 2.17.0.

## Prerequisites

Python 3.11 or later. Standard library only; `requirements.txt` is intentionally empty of third-party packages. The optional comparison needs two virtual environments with `anthropic==2.16.0` and `anthropic==2.17.0`; no request is sent and no key is needed.

## Commands

```text
python demo.py
python -m unittest discover -v
# optional, inside each SDK environment:
python compare_sdk.py
```

The `.env.example` file is a template only and is not loaded automatically. No credentials are required.

## Fixtures and expected output

`recorded-output.json` holds the accepted or rejected result for eleven URLs on both SDK versions, recorded on December 5, 2026. The tests check the standalone function against the 2.17.0 column and check the recorded differences named in the release notes.

## Limitations

The standalone function uses `urllib.parse`; production code should use the parser of the HTTP client that sends the request. `compare_sdk.py` imports a private SDK function that may move in later releases.

Views are my own and do not represent any employer, past or present.
