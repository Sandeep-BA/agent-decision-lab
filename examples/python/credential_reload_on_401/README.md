# credential_reload_on_401

**Author: Sandeep Belgavi**

Companion to the guide *ADK Python 2.16.1 Reloads the Client Certificate and the Token After a 401* on aicassindra.com
(https://aicassindra.com/blogs/adk/adk_python_2_16_1_reload_credentials_on_401.html).

`credential_reload.py` is a deterministic model of certificate-bound tokens with two caches: a token reused until 300 seconds before its 3600-second expiry, and a client certificate reloaded every 300 seconds. A tool calls an API every 70 seconds. The API accepts a call only when the token is bound to the certificate presented. The workload certificate rotates once, and three recovery policies run after a 401: none, evict the token and retry once, or evict the token and the certificate cache and retry once (the shape of ADK Python 2.16.1 for service-account credentials). It also models one recovery per credential at a time (a claim) and a generation counter that drops a late, stale cache write.

No ADK code, Google library or network call is used. The model is an original simulation of the behaviour described in ADK commits 7296be4 and 2cd8530.

Files: credential_reload.py, test_credential_reload.py, expected_output.json, requirements.txt, .env.example.

## Prerequisites

Python 3.11 or newer; recorded with Python 3.13.5 on Windows 11. Standard library only.

## Run

```
python credential_reload.py
python -m unittest -v
```

## Expected results

| Rotation at | Recovery | Failed calls of 104 | Token exchanges |
| --- | --- | --- | --- |
| 1000 s | none | 33 | 3 |
| 1000 s | evict token, retry once | 0 | 3 |
| 1000 s | evict token and certificate, retry once | 0 | 3 |
| 3200 s | none | 2 | 3 |
| 3200 s | evict token, retry once | 2 | 5 |
| 3200 s | evict token and certificate, retry once | 0 | 4 |

Five callers hitting a 401 together: 5 exchanges without a claim, 1 with it (the other 4 report a retryable error). The stale write-back scenario leaves a token bound to the old certificate in the cache without a generation check, and the new one with it. `expected_output.json` holds every field.

## Tests

Six tests: the recorded output, each of the two mismatches and the recovery that fixes it, a sweep of rotation times showing that reloading both never fails, the claim, and the generation guard.

## Limitations

- Timings are synthetic and chosen to show both mismatches; they are not taken from any deployment.
- One API, one credential, one rotation. Real token services, clock skew and network failures are not modelled.
- The claim is modelled as "first caller wins" in one tick; real concurrency is not simulated.
