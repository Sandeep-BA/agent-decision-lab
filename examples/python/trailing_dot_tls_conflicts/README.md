# A Trailing Dot Let a Traefik Router Skip Client-Certificate TLS Options: GHSA-9657-c2gv-wjpj

Author: **Sandeep Belgavi**.

Original teaching example for https://aicassindra.com/blogs/security/traefik_trailing_dot_tls_options_bypass.html.

`example.py` models Traefik's TLS-options conflict detection per entry point, before and after the fix for GHSA-9657-c2gv-wjpj (v2.11.64, v3.7.20 and v3.8.0, released 2026-11-23), written from `findConflictingRouters` and `resolveHTTPTLSOptions` in pkg/server/aggregator.go at v3.7.20. It reports conflicts, hosts served with different options, routers that fall back to the default options, and routers disabled by `core.strictTLSOptions`. `audit()` flags hosts written with a trailing dot or claimed by another owner.

## Prerequisites

CPython 3.11 or newer.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json` holds the seven fixtures; they are also the presets of the interactive lab on aicassindra.com.

## Limitations

Not Traefik code: one entry point per router line, Host rules only, unqualified option names. Upgrade rather than relying on the model. All data is synthetic. Views are my own and do not represent any employer, past or present.
