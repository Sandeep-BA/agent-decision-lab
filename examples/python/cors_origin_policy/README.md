# Reflecting the Origin Header With Credentials Lets Any Site Read Your API: Exact CORS Allowlists and Vary: Origin

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Reflecting the Origin Header With Credentials Lets Any Site Read Your API: Exact CORS Allowlists and Vary: Origin* (https://aicassindra.com/blogs/security/cors_credentialed_origin_reflection.html).

`example.py` holds the server-side policy from the guide: an exact origin allowlist with credentials, preflight method and header checks, and `Vary: Origin` on every response. `model.py` is the browser-side rule model behind the interactive lab: SameSite cookie sending, the Fetch standard CORS check, preflights and a shared cache, with nine presets.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: the policy echoes only the two listed origins and refuses null, look-alike and embedded hosts; the lab model flags reflection, Lax with a same-site subdomain, suffix, unanchored regex and null as exposing data, wildcard-with-credentials and cache-without-Vary as breaking trusted pages, and the exact list as safe.

## Limitations

A rule model, not a browser: the site is the last two host labels, and the public suffix list, third-party cookie blocking and private network access are not modelled. All data is synthetic. Views are my own and do not represent any employer, past or present.
