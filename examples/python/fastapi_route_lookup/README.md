# fastapi_route_lookup

**Author: Sandeep Belgavi**

Companion to the guide *FastAPI 0.168.5 Route Lookup Measured on 600 Routes* on aicassindra.com
(https://aicassindra.com/blogs/networking/fastapi_0_168_5_route_lookup.html).

`probe.py` builds 600 routes in four shapes (flat, grouped in prefixed routers, routers without a prefix, and a leading path parameter), dispatches requests in process and records times and answers. `measured.json` combines three runs each of FastAPI 0.168.4 and 0.168.5.

All data is synthetic. No secrets are needed; `.env.example` holds no credentials.

Files: probe.py, summarize.py, measured.json, test_measured.py, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer and one virtual environment per FastAPI version, both with starlette 1.11.2 (recorded with Python 3.13 on Windows 11).

## Run

```
pip install -r requirements.txt
python -m unittest -v
python probe.py my_measured.json
```

## Expected output

`measured.json`: medians and the range over three processes for each shape and path, and 56 answers (status, Allow header, body) that are identical in both versions.

## Tests

Three tests: the recorded answers are identical, the ranges do not overlap for late and missing routes, and the installed FastAPI gives the recorded answers.

## Limitations

- In-process ASGI calls with empty handlers. No server, socket, validation or database, so the share of a real request is much smaller.
- One laptop, one core. Run it on your own route table before quoting a number.
- `summarize.py` expects six files named `m_4.1.json` to `m_5.3.json`.
