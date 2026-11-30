# Kubernetes ClientIP Session Affinity: The Three-Hour Default and Why SNAT Pins Everyone

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Kubernetes ClientIP Session Affinity: The Three-Hour Default and Why SNAT Pins Everyone* (https://aicassindra.com/blogs/distributed/kubernetes_service_session_affinity_clientip.html).

`example.py` models Kubernetes `sessionAffinity: ClientIP` as kube-proxy v1.37.2 implements it: per-node tables keyed by the source address, a sliding timeout refreshed by each new connection, and a seeded hash standing in for the random endpoint choice. It runs five scenarios: direct clients, clients behind two ingress pods, one NAT address spread over three nodes, and a slow client with the default and a one-hour timeout.

## Prerequisites

CPython 3.11 or newer (recorded with 3.13.5 on Windows 11). Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json` holds the per-pod counts and summary figures.

## Limitations

A model of the documented rules and the kube-proxy source; no cluster was contacted. Real endpoint choice is random, so exact counts differ; the structural results (idle pods behind two proxies, per-node splits, the sliding timeout) do not. All data is synthetic. Views are my own and do not represent any employer, past or present.
