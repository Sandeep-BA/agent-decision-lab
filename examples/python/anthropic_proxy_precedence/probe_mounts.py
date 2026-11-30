"""Author: Sandeep Belgavi. Ask the installed anthropic + httpx2 which mount pattern serves each fixture URL.
Offline: builds DefaultHttpxClient and inspects its sorted mounts; sends no request.
Run inside a venv with the version under test: python probe_mounts.py > mounts-<version>.json
"""
import json, os, sys
from pathlib import Path
import anthropic, httpx2
from anthropic import DefaultHttpxClient

fx = json.loads(Path(__file__).with_name("fixtures.json").read_text(encoding="utf-8"))
out = {}
for s in fx["scenarios"]:
    for k in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "NO_PROXY", "http_proxy", "https_proxy", "all_proxy", "no_proxy"):
        os.environ.pop(k, None)
    os.environ.update(s["env"])
    kw = {}
    if s.get("proxy"): kw["proxy"] = s["proxy"]
    if "trust_env" in s: kw["trust_env"] = s["trust_env"]
    if s.get("mounts"): kw["mounts"] = s["mounts"]
    c = DefaultHttpxClient(**kw)
    url = httpx2.URL(s["url"])
    hit = next(((p.pattern, t) for p, t in c._mounts.items() if p.matches(url)), (None, None))
    proxy = None
    if hit[1] is not None:
        u = hit[1]._pool._proxy_url
        proxy = f"{u.scheme.decode()}://{u.host.decode()}:{u.port}"
    out[s["name"]] = {"route": proxy or "direct", "matched_pattern": hit[0]}
    c.close()
json.dump({"anthropic": anthropic.__version__, "routes": out}, sys.stdout, indent=2)
print()
