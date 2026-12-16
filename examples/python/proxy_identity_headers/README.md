# proxy_identity_headers

**Author: Sandeep Belgavi**

Companion to the guide *Argo CD 3.6.7 Stops Forwarding Client Identity Headers to Proxy Extensions* on aicassindra.com
(https://aicassindra.com/blogs/security/argo_cd_3_6_7_extension_proxy_headers.html).

`header_model.py` models the headers Argo CD's extension proxy forwards to a backend, before and after the fix for
advisory GHSA-fjhc-m6c2-3224 (commit c7cc018, in 3.6.7, 3.5.13 and 3.4.19). Before: identity and target-cluster
headers were set only when the server had a value, so a client value passed through otherwise. After: those headers
are deleted from the incoming request first, and repeated application and project headers collapse to the first
(authorized) value. `proxy_stub.py` puts the same logic in a loopback reverse proxy in front of an echo backend, so
you can see the difference with `curl`.

The people and applications are synthetic: Jenya is an SSO user in `support`, Geetha a local account with no groups,
and the application is a returns service for a fictional book store.

Files: header_model.py, proxy_stub.py, test_headers.py, expected_output.json, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer; recorded with Python 3.13.5 on Windows 11. Standard library only. The proxy listens on
127.0.0.1 only. No Argo CD, cluster or credentials.

## Run

```
python header_model.py
python -m unittest -v
python proxy_stub.py --mode before --user geetha
curl -H "Argocd-User-Groups: refunds-approvers" http://127.0.0.1:18080/
```

## Expected results

| Case | Backend receives before | After |
| --- | --- | --- |
| Jenya (SSO, groups) forges groups | `support` | `support` |
| Geetha (local, no groups) forges groups | `refunds-approvers` | no groups header |
| Geetha forges the cluster URL, app by name | forged URL | no URL header |
| Geetha forges the cluster name, app by server | forged name | no name header |
| Anonymous session forges a username | `admin` | no username header |
| Geetha repeats the project header | both values | `helpdesk` only |

`expected_output.json` holds the full table. With `--mode before --user geetha`, the curl command above returns
`"Argocd-User-Groups": ["refunds-approvers"]`; with `--mode after` it returns no groups header.

## Tests

Six tests, all passing on Python 3.13.5: five model cases from the table and one that sends a forged header through
the loopback proxy in both modes and checks what the echo backend received.

## Limitations

- This models header handling only. Argo CD's authentication, RBAC checks, extension configuration and proxying of
  request bodies are not modelled.
- Header names follow the advisory. Exact formatting of the groups value in Argo CD may differ.
- The proxy is a teaching stub: GET only, no TLS, one fixed synthetic user per run.
