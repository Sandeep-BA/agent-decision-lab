"""Ray 2.61 token-authentication upgrade preflight over a description of a deployment.

Author: Sandeep Belgavi. Offline. The rules restate the Ray 2.61.0 release notes (token authentication
on by default; RAY_AUTH_MODE must be 'token' or 'disabled'; every node, client and metrics scrape needs
the token; a disabled cluster rejects requests that carry an Authorization header) and KubeRay pull
request 5496 (KubeRay 1.8.0 sets RAY_AUTH_MODE=disabled when authOptions is not set). It reads a JSON
description you write; it does not contact a cluster.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path


def check(dep: dict) -> list[str]:
    findings = []
    mode = dep.get("ray_auth_mode")
    if mode not in (None, "token", "disabled"):
        findings.append(f"RAY_AUTH_MODE={mode!r} fails at startup in 2.61")
    if mode != "disabled":
        for node in dep["nodes"]:
            if not node.get("has_token"):
                findings.append(f"node {node['name']} has no token and will be rejected")
        for client in dep.get("clients", []):
            if not client.get("has_token"):
                findings.append(f"client {client['name']} has no token and will be rejected")
        for job in dep.get("scrape_jobs", []):
            if not job.get("sends_token") and not dep.get("skip_metrics_auth"):
                findings.append(f"scrape job {job['name']} will get 401")
    else:
        for proxy in dep.get("proxies", []):
            if proxy.get("adds_authorization"):
                findings.append(f"proxy {proxy['name']} must strip Authorization headers")
    if dep.get("kuberay") == "1.8" and not dep.get("auth_options_token"):
        findings.append("KubeRay 1.8 sets RAY_AUTH_MODE=disabled: authentication stays off")
    if dep.get("kuberay") == "1.7" and not dep.get("auth_options_token") and mode != "disabled":
        findings.append("KubeRay 1.7 without authOptions: head fails with 'no authentication token was found'")
    return findings


def main(argv: list[str]) -> int:
    path = Path(argv[1]) if len(argv) > 1 else Path(__file__).with_name("deployments.json")
    deployments = json.loads(path.read_text(encoding="utf-8"))["deployments"]
    print(json.dumps({d["name"]: check(d) for d in deployments}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
