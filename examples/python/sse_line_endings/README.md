# Server-Sent Events End Lines Only at CR and LF: How splitlines Cut A2A Events at U+2028, and the a2a-python 1.3.1 Fix

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Server-Sent Events End Lines Only at CR and LF: How splitlines Cut A2A Events at U+2028, and the a2a-python 1.3.1 Fix* (https://aicassindra.com/blogs/a2a/sse_line_endings_a2a_client_u2028.html).

`sse.py` has two SSE readers. One ends lines the way `str.splitlines()` (and httpx `aiter_lines()`) does; the other ends them only at CRLF, LF or CR, as the SSE specification says, holding a trailing CR back in case the next chunk starts with LF and decoding UTF-8 incrementally so a three-byte U+2028 cut between chunks is not corrupted. `example.py` sends a help-desk `status-update` event for CASE-1042 whose text contains U+2028, U+2029, U+0085, a vertical tab, a record separator or an escaped newline, serialized with `ensure_ascii=False` as a2a-python does, in one piece, 7-byte chunks and 1-byte chunks. `live_probe.py` runs the same payloads through `a2a.client.transports.http_helpers.parse_sse_stream` from the real package.

## Prerequisites

CPython 3.11 or newer. `sse.py`, `example.py` and the tests use the standard library only. The optional live probe needs the packages in `requirements.lock.txt` (a2a-sdk 1.3.0 and httpx 0.28.1; install 1.3.1 instead to see the fix).

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
pip install -r requirements.lock.txt && python live_probe.py   # optional
```

## Expected output

`expected.json`: the splitlines reader fails with `json_error: Unterminated string` for U+2028, U+2029 and U+0085 at every chunk size; the spec reader parses all of them; with `ensure_ascii=True` the splitlines reader also parses them, because the separator goes out as a ` ` escape. Vertical tab, record separator and newline never reach the wire raw: JSON escapes every character below U+0020. `recorded_a2a_1.3.0.txt` and `recorded_a2a_1.3.1.txt`: with a2a-sdk 1.3.0 `parse_sse_stream` reports the same JSON error for all three characters; with 1.3.1 every event parses.

## Limitations

The readers handle `data`, `event` and comments, not `id`, `retry` or reconnection. The live probe feeds an in-memory response, not a socket. Recorded on Windows 11, Python 3.13.5. All data is synthetic. Views are my own and do not represent any employer, past or present.
