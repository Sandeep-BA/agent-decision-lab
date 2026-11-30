# Token Streams That Arrive All at Once: Server-Sent Events Behind Buffering Proxies and Compression

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Token Streams That Arrive All at Once: Server-Sent Events Behind Buffering Proxies and Compression* (https://aicassindra.com/blogs/llm/sse_token_stream_proxy_buffering.html).

`probe.py` starts three things on 127.0.0.1 with the standard library: an origin that emits Server-Sent Events, a relay with five modes (direct, passthrough, buffer until 4,096 bytes, gzip without flushing, gzip with a sync flush per read) and a client that records when each event arrives. The relay is written for this measurement; it is not nginx or any real proxy. `recorded_localhost.json` is one run on Windows 11 with CPython 3.13.5.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`recorded_localhost.json`: 20 events 100 ms apart. Direct, passthrough and flushed gzip delivered the first event in 2 to 4 ms and kept 20 separate arrivals. The buffering relay and unflushed gzip delivered nothing until the stream ended at about 2.0 s, then all 20 events at once. Timings vary by machine; the tests use wide margins.

## Limitations

A stand-in relay on loopback. Real proxies, load balancers and CDNs have their own buffering rules; test the actual chain with the same client measurement. All data is synthetic. Views are my own and do not represent any employer, past or present.
