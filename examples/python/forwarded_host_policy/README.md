# forwarded_host_policy

**Author: Sandeep Belgavi**

Companion to the guide *Micronaut 5.3 Ignores Forwarded Headers by Default and Checks Host on Loopback Servers* on
aicassindra.com (https://aicassindra.com/blogs/java/micronaut_5_3_forwarded_headers_loopback_host.html).

Micronaut 5.3.0 (2026-12-03) changes three defaults: host resolution ignores `Forwarded` and `X-Forwarded-*` unless
`allow-forwarded` / `allow-xforwarded` is set (#14578); a listener bound to a loopback address answers only local
host names and returns `421 Misdirected Request` otherwise (#14632); and cross-origin requests are checked against the
host on management endpoints and loopback-bound servers, with `403` (#14623). This preflight reads a description of a
deployment and reports which of the three affect it.

- `policy.py`: `check_keys` (the silently ignored `allow-x-forwarded` spelling), `is_loopback_bind`,
  `host_allowed_on_loopback` and `check`, plus a runner over `deployments.json`.
- `deployments.json`: six synthetic Belgavi's Book Store services. `expected_output.json` is the runner's output.
- `test_policy.py`: tests for every rule.

## Prerequisites

Python 3.11 or newer, standard library only. Tested with Python 3.13. No Micronaut application is started.

## Run

```
python policy.py
python -m unittest -v
```

| Service | Findings |
| --- | --- |
| storefront-behind-lb | misspelt key; `X-Forwarded-*` ignored after upgrade |
| storefront-fixed | none |
| helpdesk-local-jenya | `Host: helpdesk.test` gets 421; origin `http://localhost:5173` gets 403 |
| helpdesk-local-jenya-fixed | none (name listed in `allowed-hosts-on-loopback`, origin allowed in CORS) |
| internal-reports | none (bound to `0.0.0.0`) |
| admin-tooling | management endpoint calls from another origin get 403 |

## Limitations

- A description-based check, not a request against a running server. The rules are read from the 5.3.0
  documentation sources and the three pull requests.
- The origin check is simplified: it does not model CORS pattern matching, `localhost-pass-through` or `@SameOrigin`
  on application routes.
- Explicit host, protocol and port header settings, which override both forwarded properties, are not modelled.
