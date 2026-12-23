# resumable_messages

**Author: Sandeep Belgavi**

Companion to the guide *Anthropic SDK 2.25 Resumes Responses Cut at max_tokens* on aicassindra.com
(https://aicassindra.com/blogs/llm/anthropic_sdk_2_25_resumable_messages.html).

`resume_probe.py` records what anthropic 2.25.0 sends when a Messages response stops at `max_tokens`, with and without `BetaAutoResumeMiddleware`. A local `httpx2.MockTransport` plays the API: it answers a synthetic help-desk request for Belgavi's Book Store in chunks and hands out an opaque resumption token with each chunk. No model is called and no key is needed.

Files: resume_probe.py, test_resume_probe.py, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer with anthropic 2.25.0; recorded with Python 3.13 on Windows 11.

## Run

```
python -m pip install -r requirements.txt
python resume_probe.py
python -m unittest -v
```

## Expected output

```
no middleware       {'requests': 1, 'stop_reason': 'max_tokens', 'text_chars': 68, 'complete': False, 'output_tokens': 25, 'input_tokens': 40}
max_resumes=1       {'requests': 2, 'stop_reason': 'max_tokens', 'text_chars': 150, 'complete': False, 'output_tokens': 50, 'input_tokens': 105}
max_resumes=3       {'requests': 3, 'stop_reason': 'end_turn', 'text_chars': 234, 'complete': True, 'output_tokens': 75, 'input_tokens': 195}
  request 1 {'beta': 'resumption-2026-10-08', 'resumption': {'type': 'enabled'}, 'roles': ['user'], 'max_tokens': 25, 'assistant_blocks': 0}
  request 2 {'beta': 'resumption-2026-10-08', 'resumption': {'type': 'enabled', 'token': 'tok-1'}, 'roles': ['user', 'assistant'], 'max_tokens': 25, 'assistant_blocks': 1}
  request 3 {'beta': 'resumption-2026-10-08', 'resumption': {'type': 'enabled', 'token': 'tok-2'}, 'roles': ['user', 'assistant'], 'max_tokens': 25, 'assistant_blocks': 2}
no token available  {'requests': 1, 'stop_reason': 'max_tokens', 'text_chars': 68, 'complete': False, 'output_tokens': 25, 'input_tokens': 40}
```

## Tests

Seven tests on the recorded requests: one request without the middleware, the resume count, the beta header and the `resumption` field, the tokens and the trailing assistant message, `max_tokens` per request, summed usage, and no resume without a token.

## Limitations

- The stand-in server decides when to stop and what token to return; the real service decides that itself, and its rules (for example the 24-hour token lifetime) are taken from the documentation, not observed.
- The middleware cannot be combined with `BetaRefusalFallbackMiddleware`; that combination is not run here.
- Beta feature: the header name and the behaviour can change.
