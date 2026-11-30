# Closing a Socket With Unread Data Sends a Reset, and the Client Can Lose the Response

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Closing a Socket With Unread Data Sends a Reset, and the Client Can Lose the Response* (https://aicassindra.com/blogs/networking/tcp_close_unread_data_reset.html).

`probe.py` runs a loopback server and client in one process: the client uploads a synthetic body, the server answers 413 and then closes in one of four ways (read everything first, close with the body unread, `SO_LINGER` zero, or a lingering close that shuts down writes and drains with a bound). `example.py` counts, over 10 trials, how often the client read the response.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install. Results depend on the operating system TCP stack; the recording was made on Windows 11 with CPython 3.13.5.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json` (Windows 11): with no body every mode except `SO_LINGER` zero delivers the 413 in 10 of 10 trials; with a 4,000,000-byte body, closing with the body unread and `SO_LINGER` zero deliver it in 0 of 10, while reading everything and the lingering close deliver it in 10 of 10. Reset counts are timing-dependent and are not pinned; the tests skip the reset assertions on other systems.

## Limitations

Loopback only, so timing is tight and buffers are large. A 1,000-byte body is a race and is not recorded. All data is synthetic. Views are my own and do not represent any employer, past or present.
