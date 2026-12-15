# openai_retry_callbacks

**Author: Sandeep Belgavi**

Companion to the guide *openai-python 3.69 Reports Retry Waits: on_retry, on_call_finished and call_summary* on aicassindra.com
(https://aicassindra.com/blogs/llm/openai_python_3_69_call_summary_retry_waits.html).

openai-python 3.69.0 added two client callbacks, `on_retry` and `on_call_finished`, and a `call_summary` on raw responses (pull request 4404). `retry_callbacks.py` starts a small HTTP stub on 127.0.0.1 that answers `GET /v1/models` from a scripted list of statuses and headers. It points the client at the stub with `base_url` and `max_retries=2` and records what each callback reported in four scenarios. No provider is contacted. The API key is a random value made at run time, which the stub ignores.

Files: retry_callbacks.py, test_retry_callbacks.py, recorded_run.json, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer; `pip install -r requirements.txt` (openai 3.69.0). Recorded with Python 3.13.5 on Windows 11. No network beyond localhost, no credentials.

## Run

```
python -m venv .venv
.venv/bin/pip install -r requirements.txt      # Windows: .venv\Scripts\pip
python retry_callbacks.py
python -m unittest -v
```

## Expected results

| Scenario | Stub responses | Reported |
| --- | --- | --- |
| throttled_then_ok | 429 with `retry-after-ms: 300`, 503, 200 | two `on_retry` events: 0.3 s from `retry-after-ms`, then a backoff between 0.75 and 1.0 s; finished `success`, 3 attempts, 2 retries; `call_summary` equal to the finished event |
| long_retry_after | 429 with `retry-after: 600` | no retry; finished `error`, stop `retry_delay_exceeded`, 1 attempt |
| server_says_no_retry | 503 with `x-should-retry: false` | no retry; stop `non_retryable` |
| always_503 | 503 every time | backoffs of 0.375 to 0.5 s, then 0.75 to 1.0 s; stop `retries_exhausted`, 3 attempts |

The exact delays in `recorded_run.json` include random jitter. In the failing scenarios the raised exception has no `call_summary`; only `on_call_finished` sees those calls. With openai 3.68.0, constructing the client fails with `TypeError: OpenAI.__init__() got an unexpected keyword argument 'on_retry'`.

## Tests

Five tests check stop reasons, attempt counts, delay sources and jitter ranges, and that exceptions carry no summary. They are skipped when openai older than 3.69 is installed.

## Limitations

- The stub returns small JSON bodies at once; real latency, streaming and `streaming_body` stops are not exercised.
- Only the sync client is shown. `AsyncOpenAI` accepts coroutine callbacks; the sync client does not run them.
- The library swallows exceptions raised inside callbacks and logs them at debug level; catch your own errors inside the callback.
