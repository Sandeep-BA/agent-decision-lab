# two_level_cache_write_skip

**Author: Sandeep Belgavi**

Companion to the guide *A Two-Level Cache That Skips Identical Writes Also Skips the TTL Refresh* on aicassindra.com
(https://aicassindra.com/blogs/distributed/two_level_cache_write_skip_ttl.html).

A two-level cache client skips the external write when memory already holds an identical value. That skip never refreshes expiry, so both tiers expire together, and after the external tier loses data the skip keeps it empty. `twolevel.py` implements the client with three policies and an optional marker key, the two fixes described in Argo CD pull requests 31376 and 30303 (written from scratch, not Argo CD code), and a simulation matching the companion lab.

Files: `twolevel.py` (fake external store, client, simulation), `test_twolevel.py`, `expected_output.json`.

## Prerequisites

Python 3.11 or newer; tested with Python 3.13 on Windows. Standard library only for the tests. No model provider is called and no credentials are needed.

## Run

```
python twolevel.py
python -m unittest -v
```

## Expected results

| Policy | Marker | Cold reconciles | Missed reads |
| --- | --- | --- | --- |
| skip always | off | 2 | 20 |
| skip always | on | 1 | 2 |
| skip after half the expiration | off | 0 | 20 |
| skip after half the expiration | on | 0 | 2 |
| always write | off | 0 | 2 |

Expiration 3,600 s, reconcile every 180 s, reads every 60 s, external tier flushed at second 2,400, horizon 9,000 s.

## Tests

Unit tests cover the missing TTL refresh, the half-life rewrite, marker detection after a flush, the marker's rate limit and the simulation totals.

## Limitations

- Time is simulated and values never change; real controllers write different values and restart.
- One key and one client; several replicas sharing one external tier are not modelled.
- The marker check costs one read per interval and cannot distinguish an empty tier from one that lost only some keys.
