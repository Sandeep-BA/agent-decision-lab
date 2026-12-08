# ray_auth_preflight

**Author: Sandeep Belgavi**

Companion to the guide *Ray 2.61 Turns On Token Authentication for Every Cluster: Upgrade Checklist* on
aicassindra.com (https://aicassindra.com/blogs/gpu/ray_2_61_token_auth_default.html).

Ray 2.61.0 (released 2026-12-05) turns token authentication on for every cluster unless `RAY_AUTH_MODE=disabled`.
This example checks a JSON description of a deployment, nodes, clients, Prometheus scrape jobs, proxies and the
KubeRay version, against the rules in the release notes and KubeRay pull request 5496, and lists what will break
or stay open after the upgrade.

- `preflight.py`: `check(deployment)` and a runner over `deployments.json`.
- `deployments.json`: six synthetic Belgavi's Book Store deployments. `expected_output.json` is the runner's output.
- `test_preflight.py`: unit tests for every rule.
- `ray_probe.py` and `recorded-ray-2.61.0-windows.json`: the optional local probe used in the guide. It runs
  `ray.init()` in child processes with a fresh home directory and records whether a token file is created and how
  `RAY_AUTH_MODE` values are validated.

## Prerequisites

Python 3.11 or newer. `preflight.py` and the tests use the standard library only. The probe needs `ray==2.61.0`
(see `requirements.txt`) and starts a local single-node Ray instance per case.

## Run

```
python preflight.py
python -m unittest -v
python ray_probe.py        # optional; needs ray==2.61.0
```

Recorded probe (Ray 2.61.0, CPython 3.13.5, Windows): no `RAY_AUTH_MODE` starts and writes a 64-character token
to `~/.ray/auth_token`; `disabled` starts without a token; `off` and an empty value raise
`ValueError: Invalid RAY_AUTH_MODE ...: set it to 'token' or 'disabled'.`

## Limitations

- The preflight reads a description you write. It cannot discover a node you forgot to list.
- Multi-node clusters, the dashboard, metrics endpoints and KubeRay were not run; those rules come from the
  release notes and the KubeRay pull request.
- The probe covers only `ray.init()` on one Windows machine.
