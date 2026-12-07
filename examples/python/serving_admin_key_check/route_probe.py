"""Probe a running server's routes and compare status codes with the table. Author: Sandeep Belgavi.

Only point this at a server you are allowed to test. DEFAULT_ROUTES are for the
local stand-in in the tests; on a real server /flush_cache and
/configure_logging have effects, so the CLI requires you to name the admin routes.
The probe reads the status code only.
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


def parse_route(text):
    method, _, path = text.partition(":")
    if method not in ("GET", "POST") or not path.startswith("/"):
        raise ValueError(f"route must look like METHOD:/path, got {text!r}")
    return method, path


def main(argv):
    """CLI: the two admin routes are mandatory, because the defaults have side effects."""
    import argparse, os
    ap = argparse.ArgumentParser(description="Compare a server's route auth with the SGLang v1.0.0 table.")
    ap.add_argument("base")
    ap.add_argument("--normal", default="GET:/v1/models", help="inference route, METHOD:/path")
    ap.add_argument("--admin-optional", required=True, help="a harmless admin-optional route, METHOD:/path")
    ap.add_argument("--admin-force", required=True, help="a harmless admin-force route, METHOD:/path")
    a = ap.parse_args(argv)
    routes = {"normal": parse_route(a.normal), "admin_optional": parse_route(a.admin_optional), "admin_force": parse_route(a.admin_force)}
    rows = probe(a.base, os.environ.get("PROBE_API_KEY") or None, os.environ.get("PROBE_ADMIN_KEY") or None, routes)
    print(json.dumps(rows, indent=2))
    return 0 if all(r["match"] for r in rows) else 1


if __name__ == "__main__":
    import sys
    sys.exit(main(sys.argv[1:]))
