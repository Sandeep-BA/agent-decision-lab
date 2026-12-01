# Anthropic SDK 2.15 Preserves Fresh Tokens After Late 401 Responses

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Anthropic SDK 2.15 Preserves Fresh Tokens After Late 401 Responses* (https://aicassindra.com/blogs/llm/anthropic_python_sdk_2_15_late_401_refresh.html).

`probe_sdk.py` runs a real `anthropic.Anthropic` client with a `credentials=` provider against a fake API on 127.0.0.1 that revokes tokens, and reports refreshes for a late 401 and for `max_retries=0`. `model.py` is the same rule set as the interactive lab. Recorded outputs for 2.14.0 and 2.15.0 are included.

## Prerequisites

CPython 3.11 or newer. The model and recorded tests need nothing else. The live test needs `pip install -r requirements.txt`. No real token or Anthropic endpoint is used.

## Commands

From this directory:

```text
python model.py
python probe_sdk.py           # with anthropic installed
python -m unittest -v test_example.py
```

## Expected output

Recorded: in the late-401 case 2.14.0 called the credentials provider 3 times and 2.15.0 twice; with `max_retries=0`, 2.14.0 kept sending the revoked token and 2.15.0 refreshed it.

## Limitations

Synthetic tokens and a local fake API. The cross-process credentials-file loop fixed in the same release is not exercised here. All data is synthetic. Views are my own and do not represent any employer, past or present.

## Configuration

The accompanying `.env.example` documents optional settings. Offline tests need no secrets.
