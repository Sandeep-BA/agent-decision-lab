# An HTTP 304 Updates Metadata Without Replacing the Cached Body

Author: **Sandeep Belgavi**.

Original teaching example, companion to *An HTTP 304 Updates Metadata Without Replacing the Cached Body* (https://aicassindra.com/blogs/networking/http_304_not_modified_metadata_update.html).

`revalidate.py` runs a local origin (http.server on 127.0.0.1) and four client caches that replay one request timeline over real HTTP with a simulated clock: storing the 304 itself, keeping the old header fields, merging every 304 header field, and updating header fields except Content-Length as RFC 9111 sections 3.2 and 4.3.4 require. `example.py` also shows that `urllib.request` raises `HTTPError` on a 304.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`. The RFC 9111 cache makes 4 origin requests (2 answered with 304) and serves the right body all 10 times. Storing the 304 or merging its `Content-Length: 0` serves 7 wrong (empty) bodies. Keeping the old `max-age=2` instead of the 304's `max-age=60` costs 7 origin requests instead of 4.

## Limitations

One resource, one cache entry, `max-age` only; `Vary`, `Age`, heuristic freshness, `no-cache` and ranges are not modelled. All data is synthetic. Views are my own and do not represent any employer, past or present.
