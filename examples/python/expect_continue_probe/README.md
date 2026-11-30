# curl Waits Before Sending a Large Request Body: Expect 100-continue and the One Second Timeout

Author: **Sandeep Belgavi**.

Original teaching example, companion to *curl Waits Before Sending a Large Request Body: Expect 100-continue and the One Second Timeout* (https://aicassindra.com/blogs/networking/http_expect_100_continue_delay.html).

`servers.py` starts three loopback upload servers on Python's `http.server`: one that never answers `Expect: 100-continue`, one that sends `100 Continue`, and one that refuses bodies above 1,500,000 bytes on the headers alone. `raw_client.py` sends only the headers and reports the first answer; `probe_curl.py` times curl uploads of 1,000 bytes to 2 MiB with and without the header and with a shorter expectation timeout.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install for `example.py` and the tests. The timed probe and its tests need curl on the PATH or in the `CURL` variable; recorded with curl 8.9.0 and 8.22.0 on Windows 11.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: nothing within 0.3 s from the silent server, `HTTP/1.1 100 Continue` from the inviting one, `HTTP/1.1 413 Content Too Large` from the refusing one. `recorded/`: no expectation at 1,048,575 bytes, about one second added at 1,048,577 bytes and 2 MiB against the silent server, no wait with `-H "Expect:"` or an answering server, about 0.2 s with `--expect100-timeout 0.2`, and a 413 without the body read.

## Limitations

Loopback only, HTTP/1.1 only. Timings vary by machine; the tests check classes with wide margins. All data is synthetic. Views are my own and do not represent any employer, past or present.
