"""Probe a running server's routes and compare status codes with the table. Author: Sandeep Belgavi.

Only point this at a server you are allowed to test. Use a harmless admin-force
route; the probe reads the status code only.
"""
import json, urllib.error, urllib.request
from authtable import LEVELS, expected_matrix

DEFAULT_ROUTES = {"normal": ("GET", "/v1/models"), "admin_optional": ("POST", "/flush_cache"), "admin_force": ("POST", "/configure_logging")}


def status_of(base, method, path, token, timeout=10):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    req = urllib.request.Request(base.rstrip("/") + path, data=b"{}" if method == "POST" else None, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code


def probe(base, api_key, admin_key, routes=DEFAULT_ROUTES):
    expected = expected_matrix(api_key, admin_key)
    creds = {"none": None, "api_key": api_key, "admin_key": admin_key}
    rows = []
    for lvl in LEVELS:
        method, path = routes[lvl]
        for name, tok in creds.items():
            got = status_of(base, method, path, tok)
            want = expected[(lvl, name)]
            ok = (got < 400) == (want == 200) and (want == 200 or got == want)
            rows.append({"level": lvl, "path": path, "credential": name, "expected": want, "got": got, "match": ok})
    return rows


if __name__ == "__main__":
    import os, sys
    base = sys.argv[1]
    print(json.dumps(probe(base, os.environ.get("PROBE_API_KEY") or None, os.environ.get("PROBE_ADMIN_KEY") or None), indent=2))
