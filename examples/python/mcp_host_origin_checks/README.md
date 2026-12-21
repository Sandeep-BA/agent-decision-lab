# mcp_host_origin_checks

**Author: Sandeep Belgavi**

Companion to the guide *MCP Python SDK 2.4 Rejects Duplicate Host and Origin Headers* on aicassindra.com
(https://aicassindra.com/blogs/mcp/mcp_python_sdk_2_4_host_origin_duplicate_headers.html).

`probe.py` calls the SDK's own `TransportSecurityMiddleware.validate_request` on twelve synthetic requests built as ASGI scopes, so duplicate headers reach the check as a server would pass them. `wire.py` starts a local uvicorn server and sends three raw requests over a socket.

Files: probe.py, wire.py, test_probe.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer; recorded with mcp 2.3.0 and 2.4.0, uvicorn 0.58.0 and h11 0.16.0, each SDK version in its own virtual environment, with Python 3.13 on Windows 11.

## Run

On Linux or macOS, use `.venv-new/bin/python` in place of `.venv-new/Scripts/python`.

```
python -m venv .venv-new && .venv-new/Scripts/python -m pip install -r requirements.txt
.venv-new/Scripts/python probe.py
.venv-new/Scripts/python wire.py
.venv-new/Scripts/python -m unittest -v
python -m venv .venv-old && .venv-old/Scripts/python -m pip install mcp==2.3.0 uvicorn==0.58.0 h11==0.16.0
.venv-old/Scripts/python probe.py
.venv-old/Scripts/python wire.py
```

## Expected output

```
mcp 2.3.0
  plain local                  accepted
  no origin                    accepted
  upper-case host              rejected 421
  upper-case origin            rejected 403
  non-numeric port             accepted
  empty port                   accepted
  foreign host                 rejected 421
  foreign origin               rejected 403
  two hosts, allowed first     accepted
  two hosts, foreign first     rejected 421
  two origins, allowed first   accepted
  extension origin             rejected 403
mcp 2.4.0
  plain local                  accepted
  no origin                    accepted
  upper-case host              accepted
  upper-case origin            accepted
  non-numeric port             rejected 421
  empty port                   rejected 421
  foreign host                 rejected 421
  foreign origin               rejected 403
  two hosts, allowed first     rejected 421
  two hosts, foreign first     rejected 421
  two origins, allowed first   rejected 403
  extension origin             accepted
mcp 2.3.0, uvicorn 0.58.0, h11 0.16.0
  one host                       HTTP/1.1 200 OK
  host twice, allowed first      HTTP/1.1 400 Bad Request
  origin twice, allowed first    HTTP/1.1 200 OK
mcp 2.4.0, uvicorn 0.58.0, h11 0.16.0
  one host                       HTTP/1.1 200 OK
  host twice, allowed first      HTTP/1.1 400 Bad Request
  origin twice, allowed first    HTTP/1.1 403 Forbidden
```

## Tests

Four tests: the twelve requests against the table of the installed version, foreign hosts and origins rejected on every version, disabled protection accepting everything, and `validate_origin=False` skipping only the origin check (skipped on 2.3.0, which has no such switch).

## Limitations

- Only the SDK check and one local server; proxies and other ASGI servers were not run.
- h11 refuses a duplicate Host before the application, so the 421 path matters for other servers and proxies.
- Accepting `localhost:evil.example` in 2.3.0 is a matching gap, not a browser attack by itself.
