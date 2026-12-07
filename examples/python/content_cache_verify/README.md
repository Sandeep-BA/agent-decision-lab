# Helm 4.3.3 Verifies a Chart Before Caching It Under a Repository-Supplied Digest

Author: **Sandeep Belgavi**.

Companion article: https://aicassindra.com/blogs/security/helm_4_3_3_chart_cache_unverified_digest.html

A content-addressed cache with a `verify_on_write` switch and an audit, replaying the two-repository cache attack fixed in Helm 4.3.3. Not Helm code.

## Prerequisites

Python 3.11 or later. Standard library only; `requirements.txt` is empty on purpose.

## Commands

```text
python demo.py
python -m unittest discover -v
```

The `.env.example` file is a template only and is not loaded automatically. No credentials are required.

## Fixtures and expected output

All data is synthetic (Belgavi's Book Store help-desk cases and services). Verification off: the trusted request is served the planted bytes and the trusted repository is never contacted. On: the planted download is rejected and the trusted bytes are cached. On, after an older client poisoned the cache: the planted entry is still served, and the audit reports it. `recorded-output.json` is the output of `python demo.py` on December 7, 2026.

## Limitations

Models the cache logic only; it does not read Helm's cache format. To adapt the audit to a Helm content cache directory, check that each file's name matches its SHA-256 before relying on it, or simply clear the cache after upgrading.

Views are my own and do not represent any employer, past or present.
