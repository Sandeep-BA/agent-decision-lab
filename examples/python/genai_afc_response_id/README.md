# Google Gen AI Python SDK 3.7 Returns the Call ID in Automatic Function Calling

Author: **Sandeep Belgavi**.

Companion article: https://aicassindra.com/blogs/llm/google_genai_3_7_afc_function_response_id.html

`probe.py` serves two mocked model turns through an `httpx2.MockTransport`, lets automatic function calling run a book-store tool for two parallel calls, and prints the function responses the SDK sends back. `pairing.py` is the id-pairing helper for hand-written loops.

## Prerequisites

Python 3.11 or later. Install one of `requirements-3.6.1.txt` or `requirements-3.7.0.txt` in its own virtual environment. No API key and no network access are used; the ids in the mocked response are written by hand.

## Commands

```text
python -m pip install -r requirements-3.7.0.txt
python probe.py
python -m unittest discover -v
```

The `.env.example` file is a template only and is not loaded automatically. No credentials are required.

## Fixtures and expected output

Recorded on December 6, 2026 (`recorded-output.json`): 3.6.1 sends two `order_status` responses with `id` null; 3.7.0 sends them with ids `call_a` and `call_b`. Both versions made two requests and returned the same final text. The tests assert ids when the installed SDK is 3.7.0 or later and are skipped when the SDK is not installed.

## Limitations

Mocked transport only: this shows what the SDK sends, not how a live model uses the ids.

Views are my own and do not represent any employer, past or present.
