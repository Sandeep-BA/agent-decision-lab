"""Which hop does an anthropic-sdk-python client use: direct, the environment proxy or proxy=?

Author: Sandeep Belgavi. Original model for
https://aicassindra.com/blogs/llm/anthropic_python_sdk_2_14_proxy_precedence.html

It reimplements, for host names only, how DefaultHttpxClient built its proxy mounts in 2.13.0 and 2.14.0
(anthropic/_base_client.py) and how httpx2 turns HTTP_PROXY, HTTPS_PROXY, ALL_PROXY and NO_PROXY into
mount patterns and picks the most specific match (httpx2/_utils.py, URLPattern.priority).
probe.py checks the model against the real packages; measured.jsonl is a recorded run.
Limits: no IP or CIDR entries in NO_PROXY, no ports in patterns, and on Windows and macOS urllib falls back
to the system proxy settings when no proxy variable is set, which this model does not read.
"""
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

VERSIONS = ("2.13.0", "2.14.0")


def env_mounts(env):
    """httpx2.get_environment_proxies for host-name entries: pattern -> proxy URL or None (direct)."""
    low = {k.lower(): v for k, v in env.items() if v}
    mounts = {}
    for scheme in ("http", "https", "all"):
        if low.get(scheme + "_proxy"):
            mounts[scheme + "://"] = low[scheme + "_proxy"]
    for host in [h.strip() for h in low.get("no_proxy", "").split(",")]:
        if host == "*":
            return {}
        if not host:
            continue
        if "://" in host:
            mounts[host] = None
        elif host.lower() == "localhost" or host.startswith("*."):
            mounts["all://" + host] = None
        elif "/" not in host:
            mounts["all://*" + host] = None
    return mounts


def parse(pattern):
    scheme, rest = pattern.split("://", 1)
    return ("" if scheme == "all" else scheme), ("" if rest in ("", "*") else rest)


def matches(pattern, scheme, host):
    ps, ph = parse(pattern)
    if ps and ps != scheme:
        return False
    if not ph:
        return True
    if ph.startswith("*."):
        return re.fullmatch(r".+\." + re.escape(ph[2:]), host) is not None
    if ph.startswith("*"):
        return re.fullmatch(r"(.+\.)?" + re.escape(ph[1:]), host) is not None
    return host == ph


def priority(pattern):
    ps, ph = parse(pattern)
    return (0 if ph else 2, -len(ph), -len(ps))


def mounts_for(version, env, proxy=None, trust_env=True, user_mounts=None):
    if version not in VERSIONS:
        raise ValueError("version must be 2.13.0 or 2.14.0")
    user_mounts = user_mounts or {}
    if version == "2.13.0":
        # proxy= reaches httpx2 as its own all:// mount; the SDK's environment mounts are applied over it,
        # whatever trust_env says, and the caller's mounts over both.
        m = {"all://": proxy} if proxy else {}
        m.update(env_mounts(env))
    else:
        m = {"all://": proxy} if proxy else (env_mounts(env) if trust_env else {})
    m.update(user_mounts)
    return m


def route(version, url, env, proxy=None, trust_env=True, user_mounts=None):
    parts = urlsplit(url)
    m = mounts_for(version, env, proxy, trust_env, user_mounts)
    for pattern in sorted(m, key=priority):
        if matches(pattern, parts.scheme, parts.hostname or ""):
            return ("direct" if m[pattern] is None else m[pattern]), pattern
    return "direct", None


def main():
    fixtures = json.loads(Path(__file__).with_name("fixtures.json").read_text(encoding="utf-8"))
    out = {}
    for s in fixtures["scenarios"]:
        for v in VERSIONS:
            hop, pattern = route(v, s["url"], s["env"], s.get("proxy"), s.get("trust_env", True), s.get("mounts"))
            out.setdefault(s["name"], {})[v] = {"route": hop, "matched_pattern": pattern}
    json.dump(out, sys.stdout, indent=2)
    print()


if __name__ == "__main__":
    main()
