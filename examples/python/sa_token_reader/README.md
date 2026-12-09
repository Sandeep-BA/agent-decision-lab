# sa_token_reader

**Author: Sandeep Belgavi**

Companion to the guide *Kubernetes Bound ServiceAccount Tokens Expire: Re-Read the File and Check the Audience* on
aicassindra.com (https://aicassindra.com/blogs/distributed/kubernetes_bound_service_account_token_refresh.html).

A simulation, with a temporary file and a fake clock, of the kubelet replacing a projected ServiceAccount token at
80 percent of its lifetime and of three client patterns calling an API that accepts a token until its expiry:

- `StartupCachedToken` reads the file once;
- `ProjectedToken` re-reads the file when its copy is older than `max_age` seconds;
- `call_with_token` re-reads and retries once on `401`.

The simulated kubelet writes the new token to a temporary file and renames it over the old one, so a reader always
sees a complete token; the real kubelet does the same with a timestamped directory and a `..data` symbolic link.
`worst_phase` tries every client start time within the interval and reports the worst case. Tokens are synthetic
labels such as `token-2-exp-1080`, not JWTs. The service is a Belgavi's Book Store returns-policy reader.

Files: `token_reader.py`, `test_token_reader.py`, `expected_output.json` (output of `python token_reader.py`).

## Prerequisites

Python 3.11 or newer, standard library only. Tested with Python 3.13. No cluster is needed.

## Run

```
python token_reader.py
python -m unittest -v      # about 25 seconds: the phase scans run many simulations
```

| Token lifetime | Client | Worst-case 401 responses (requests every 10 s) |
| --- | --- | --- |
| 1 hour | read once at startup | every request from second 3,600 |
| 1 hour | re-read every 5 minutes | 0 |
| 10 minutes | re-read every 5 minutes | 24 |
| 10 minutes | re-read every 5 minutes, retry on 401 | 0 |
| 10 minutes | re-read every minute | 0 |

The tests also check the article's rule of thumb, `0.8 T + R < T`, for several lifetimes.

## Limitations

- No real kubelet, API server, jitter or volume sync timing; `sync_delay` is an input you choose.
- The default admission-injected token is extended to one year by `--service-account-extend-token-expiration`
  (on by default), so a startup-cached client fails at one hour only where that extension is off or for custom
  projected tokens. The simulation shows the unextended case.
- Audience validation is described in the article, not simulated here; validate audiences with TokenReview.
