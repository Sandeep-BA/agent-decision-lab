# HTTP/2 GOAWAY Says Which Requests Are Safe to Retry: Read the Last Stream ID

Author: **Sandeep Belgavi**.

Companion article: https://aicassindra.com/blogs/networking/http2_goaway_last_stream_id_retry.html

An in-memory HTTP/2 client and server built with the `h2` state machine. The server reads four POST requests and sends GOAWAY with a last stream identifier of 3; the client classifies each stream by RFC 9113 sections 6.8 and 8.7.

## Prerequisites

Python 3.11 or later and `h2==4.3.0` (pinned in `requirements.txt`). No network access is used.

## Commands

```text
python -m pip install -r requirements.txt
python demo.py
python -m unittest discover -v
```

The `.env.example` file is a template only and is not loaded automatically. No credentials are required.

## Fixtures and expected output

Expected: client streams 1, 3, 5 and 7; GOAWAY last stream 3 with NO_ERROR; streams 5 and 7 classified as unprocessed and safe to replay on a new connection; streams 1 and 3 as possibly processed; opening a new stream on the old connection raises a protocol error. `recorded-output.json` is the output of `demo.py` on December 5, 2026.

## Limitations

No sockets, TLS, proxies or real servers. Client libraries differ in whether they replay unprocessed streams automatically; check yours before adding application retries.

Views are my own and do not represent any employer, past or present.
