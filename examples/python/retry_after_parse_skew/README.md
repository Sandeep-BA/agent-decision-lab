# Retry-After Is Seconds or an HTTP Date: Parse Both, Use the Server Clock, Cap the Wait

Author: **Sandeep Belgavi**.

Original teaching example for https://aicassindra.com/blogs/networking/retry_after_seconds_or_http_date.html.

`retry_after.py` parses `Retry-After` (RFC 9110 section 10.2.3) as delay-seconds or an HTTP-date in all three formats, measures a date against the response's own `Date` header so client clock skew does not distort the wait, caps it, and adds jitter that never shortens the hint or passes the cap; values outside the grammar fall back to capped exponential backoff. `demo.py` prints every form with a client clock 2 minutes fast. `java/RetryAfter.java` is the same parser for JDK 17+.

Prerequisites: CPython 3.11 or newer (recorded with 3.13.5 on Windows 11). Standard library only; `requirements.txt` is intentionally empty. `.env.example` documents that nothing is read from the environment. No network, no credentials and no model call.

From this directory:

```text
python demo.py
python -m unittest -v test_retry_after.py
cd java && javac -d out RetryAfter.java && java -cp out RetryAfter
```

Expected output: `expected.json` (a date meaning 120 s reads as 120 s using the `Date` header and as 0 s using the fast client clock alone; 86400 is capped at 300 s; `-5`, `1.5` and `soon` fall back to backoff). The Java program prints `RetryAfter: all checks passed`.

Limitations: the cap and jitter values are teaching defaults. The parser does not track a retry budget; count attempts separately. Views are my own and do not represent any employer, past or present.
