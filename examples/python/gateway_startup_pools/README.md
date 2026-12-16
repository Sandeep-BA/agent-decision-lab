# gateway_startup_pools

**Author: Sandeep Belgavi**

Companion to the guide *LiteLLM 1.113.5 Refuses to Start Without Its Database Pool: Fail Fast at Boot* on aicassindra.com
(https://aicassindra.com/blogs/llm/litellm_1_113_5_database_startup_fail_fast.html).

`gateway_model.py` simulates a gateway with two database pools: an ORM connection used for master-key administration
and a native pool that serves virtual-key lookups. It compares three startup policies described in LiteLLM pull
requests 56427 and 56443 (released in 1.113.5 and 1.112.7 on December 15, 2026):

- `check_one`: boot checks only the ORM pool (the old behaviour);
- `check_all`: boot refuses to start if any pool cannot connect (the new default);
- `check_all_allow_degraded`: start without a failed pool, except after a TLS failure.

Pool states are `ok`, `refused`, `blackhole` (drops packets) and `tls_mismatch`. A black-holed dial waits the connect
timeout, or the pool timeout when the connect timeout is ignored or set to 0.

It does not run LiteLLM. Every number is arithmetic on the documented defaults (5 s connect, 60 s pool), not a measurement.

Files: gateway_model.py, test_gateway_model.py, expected_output.json, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer; recorded with Python 3.13.5 on Windows 11. Standard library only.

## Run

```
python gateway_model.py
python gateway_model.py --json
python -m unittest -v
```

## Expected output

```
check_one                  starts=True  ready     master=200 virtual=503
check_all                  starts=False not ready master=none served virtual=none served
check_all_allow_degraded   starts=False not ready master=none served virtual=none served
connect ignored (old)      boot wait 60 s, starts=True  first virtual-key request: waits 60 s, 503
connect 5 s (new default)  boot wait  5 s, starts=False first virtual-key request: refused at boot
connect 0 (opt out)        boot wait 60 s, starts=False first virtual-key request: refused at boot
```

## Tests

Seven tests, all passing on Python 3.13.5: the full expected output, the old policy being ready while virtual keys
fail, both new policies refusing a TLS mismatch, the black-hole waits, `check_all` never starting with any failed pool
(all 16 state pairs), a degraded start that still serves master keys, and input validation.

## Limitations

- Two pools and one request of each kind. Real gateways have caches, secret stores and provider clients too.
- A TLS mismatch fails immediately and a refused port fails immediately; real handshakes take some time.
- The pull request notes that a server that accepts TCP and then stalls in TLS still waits the pool timeout; this
  model does not include that stall.
- Exit codes and multi-worker behaviour are not modelled.
