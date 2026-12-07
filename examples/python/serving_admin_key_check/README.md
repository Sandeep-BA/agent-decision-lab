# SGLang 1.0 Upgrade: Admin Routes Need Their Own Key and Ignored Settings Now Stop Startup

Author: **Sandeep Belgavi**.

Companion article: https://aicassindra.com/blogs/gpu/sglang_1_0_admin_key_rejected_settings.html

An independent restatement of the SGLang v1.0.0 route auth table (normal, admin-optional, admin-force) with a configuration check, and a probe that compares a running server's status codes with the table.

## Prerequisites

Python 3.11 or later. Standard library only; `requirements.txt` is empty on purpose.

## Commands

```text
python demo.py
PROBE_API_KEY=... PROBE_ADMIN_KEY=... python route_probe.py http://host:port
python -m unittest discover -v
```

The `.env.example` file is a template only and is not loaded automatically. No credentials are required.

## Fixtures and expected output

All data is synthetic (Belgavi's Book Store help-desk cases and services). The table: no keys opens inference and admin-optional routes and gives 403 on admin-force routes; an admin key without an API key leaves inference open and is reported as an error; the API key never unlocks admin-force routes. The probe tests run against a local stand-in server that implements the table. `recorded-output.json` is the output of `python demo.py` on December 7, 2026.

## Limitations

Written from release notes and source, not copied from SGLang, so it can drift; it describes v1.0.0 only. The stand-in shows the probe logic works, not that SGLang behaves this way. The default admin routes `/flush_cache` and `/configure_logging` have effects; pass your own harmless routes and never probe production without approval.

Views are my own and do not represent any employer, past or present.
