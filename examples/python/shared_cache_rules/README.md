# A CDN Served One Customer Account Page to Another: Shared Caches, Cache-Control private, Vary and Set-Cookie

Author: **Sandeep Belgavi**.

Original teaching example, companion to *A CDN Served One Customer Account Page to Another: Shared Caches, Cache-Control private, Vary and Set-Cookie* (https://aicassindra.com/blogs/networking/shared_cache_personalized_response.html).

`cache.py` implements the parts of RFC 9111 that decide whether a shared cache may store and reuse a personalised response: no-store, private, Authorization (section 3.5), explicit or heuristic cacheability, s-maxage over max-age, Vary matching including `Vary: *`, plus two CDN settings: request headers in the cache key and a minimum TTL that overrides the origin. `example.py` sends four customers through one cache under nine header and configuration choices.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: `max-age=60` leaks one customer page to two others; `private` and `no-store` stop it; a CDN minimum TTL of 300 s brings it back; a request with Authorization is protected until the response adds `public`; a cacheable page with Set-Cookie hands every customer the first customer cookie; `Vary: Cookie` and a cookie in the cache key prevent the leak.

## Limitations

A model of the rules, not of any CDN; no validation, Age or stale handling. All data is synthetic. Views are my own and do not represent any employer, past or present.
