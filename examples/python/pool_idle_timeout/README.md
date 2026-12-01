# A Pooled Connection Closed by an Idle Timeout Fails the Next Request: Keep Max Idle Below the Timeout and Retry Only Safe Calls

Author: **Sandeep Belgavi**.

Original teaching example, companion to *A Pooled Connection Closed by an Idle Timeout Fails the Next Request: Keep Max Idle Below the Timeout and Retry Only Safe Calls* (https://aicassindra.com/blogs/networking/pooled_connection_idle_timeout_reset.html).

`probe.py` starts, on 127.0.0.1, an HTTP/1.1 origin that counts requests and a relay in front of it with a 0.6 second idle timeout that either closes idle flows cleanly or forgets them and resets the next packet. A urllib3 PoolManager sends a request, waits past the timeout, and sends a GET or POST with and without retries, and with a client-side idle limit.

## Prerequisites

CPython 3.11 or newer and `pip install -r requirements.txt` (urllib3 2.8.0, the release current on 18 November 2026).

## Commands

From this directory:

```text
python probe.py
python -m unittest -v test_example.py
```

## Expected output

`recorded-urllib3-2.8.0.json`. After a clean close the pool opens a new connection and both GET and POST succeed. After a silent drop, both fail without retries; with Retry(total=3) the GET is retried and succeeds while the POST raises ProtocolError and never reaches the origin; closing pooled connections idle for more than half the path timeout makes the POST succeed with no retry.

## Limitations

Loopback only; a real middlebox may drop packets silently instead of resetting, which turns the reset into a timeout. Timing-based: on a heavily loaded machine increase IDLE_S. All data is synthetic. Views are my own and do not represent any employer, past or present.
