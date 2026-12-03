# Kubernetes Rolling Update Fenceposts

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Rolling Update Percentages Round in Opposite Directions on Small Deployments* (https://aicassindra.com/blogs/distributed/kubernetes_rolling_update_surge_rounding.html).

`example.py` resolves `maxSurge` (rounded up) and `maxUnavailable` (rounded down) for a replica count, applies the controller's rule that forces one unavailable pod when both resolve to zero, and the API validation that rejects both written as zero. It is a transcription for exploring values, not the controller's code.

## Prerequisites

CPython 3.11 or newer (recorded with 3.13). Standard library only. No cluster is contacted.

## Commands

From this directory:

```text
python example.py                                   # the services in fixtures.json
python example.py --replicas 3 --max-surge 0% --max-unavailable 25%
python example.py --write                           # refresh expected.json
python -m unittest -v test_example.py
```

## Expected output

With the default 25%/25%: 1, 2 and 3 replicas give surge 1 and unavailable 0 (a surge-only rollout), 4 replicas give 1 and 1, 10 replicas give 3 and 2. Three replicas with `maxSurge: 0%` and `maxUnavailable: 25%` give surge 0 and a forced unavailable of 1, so two of three pods serve during each step.

## Limitations

Models only the two fencepost values. Readiness, `minReadySeconds`, quotas, scheduling and PodDisruptionBudgets also shape a real rollout and are not simulated. All data is synthetic. Views are my own and do not represent any employer, past or present.

## Configuration

`.env.example` documents the settings; this example needs none.
