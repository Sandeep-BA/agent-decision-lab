"""Micronaut 5.3 preflight: forwarded headers, loopback Host check and origin check.

Author: Sandeep Belgavi. Offline. Rules restate the Micronaut 5.3.0 documentation sources and pull
requests 14578 (forwarded headers ignored by default), 14632 (loopback-bound listeners answer only
local host names, otherwise 421) and 14623 (cross-origin requests checked; 403). It reads a short
description of a deployment, not a running server.
"""
from __future__ import annotations

import ipaddress
import json
import sys
from pathlib import Path

KNOWN = {
    "micronaut.server.host-resolution.allow-forwarded",
    "micronaut.server.host-resolution.allow-xforwarded",
}
MISSPELT = {
    "micronaut.server.host-resolution.allow-x-forwarded":
        "micronaut.server.host-resolution.allow-xforwarded",
}


def check_keys(keys: list[str]) -> list[str]:
    return [f"{k} is ignored by Micronaut; use {MISSPELT[k]}" for k in keys if k in MISSPELT]


def is_loopback_bind(address: str) -> bool:
    if address == "localhost":
        return True
    try:
        return ipaddress.ip_address(address.strip("[]")).is_loopback
    except ValueError:
        return False


def host_allowed_on_loopback(host: str, dep: dict) -> bool:
    h = host.lower().split(":")[0] if not host.startswith("[") else host.lower().split("]")[0] + "]"
    if h == "localhost" or h.endswith(".localhost"):
        return True
    try:
        ip = ipaddress.ip_address(h.strip("[]"))
        if ip.is_loopback or (ip.version == 6 and ip.ipv4_mapped is not None and ip.ipv4_mapped.is_loopback):
            return True
    except ValueError:
        pass
    allowed = {x.lower() for x in dep.get("allowed_hosts_on_loopback", [])}
    return h in allowed or h == dep.get("bind", "").lower()


def check(dep: dict) -> list[str]:
    findings = check_keys(dep.get("config_keys", []))
    keys = set(dep.get("config_keys", []))
    proxy = dep.get("proxy_sets")
    if proxy == "x-forwarded" and "micronaut.server.host-resolution.allow-xforwarded" not in keys:
        findings.append("X-Forwarded-* from the proxy is ignored in 5.3: generated links and HTTPS redirects use the internal host and scheme")
    if proxy == "forwarded" and "micronaut.server.host-resolution.allow-forwarded" not in keys:
        findings.append("Forwarded from the proxy is ignored in 5.3")
    if proxy is None and keys & KNOWN:
        findings.append("forwarded headers enabled without a proxy that overwrites them: clients can choose the host")
    loopback = is_loopback_bind(dep.get("bind", "0.0.0.0")) and not dep.get("proxy_protocol")
    if loopback and dep.get("loopback_host_check", True):
        for host in dep.get("reached_as", []):
            if not host_allowed_on_loopback(host, dep):
                findings.append(f"requests for Host {host} get 421 Misdirected Request")
    origin_check = dep.get("origin_check", "localhost")
    for origin in dep.get("browser_origins", []):
        if origin in dep.get("cors_allowed_origins", []):
            continue
        if origin_check == "all" or (origin_check == "localhost" and loopback):
            findings.append(f"requests from origin {origin} get 403")
        elif origin_check in ("annotated", "localhost") and dep.get("calls_management_endpoints"):
            findings.append(f"management endpoint calls from origin {origin} get 403")
    return findings


def main(argv: list[str]) -> int:
    path = Path(argv[1]) if len(argv) > 1 else Path(__file__).with_name("deployments.json")
    deps = json.loads(path.read_text(encoding="utf-8"))["deployments"]
    print(json.dumps({d["name"]: check(d) for d in deps}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
