"""When may a private cache reuse a response without asking? Offline model. Author: Sandeep Belgavi.

A simplified version of RFC 9111 sections 4.2 and 5.2.2 for one URL, one GET response with status 200
and a private browser cache. All times are whole seconds.
"""
import itertools
import json
import sys

DIRECTIVES = ("none", "max_age", "max_age_0", "no_cache", "no_store", "private")
VALIDATORS = ("last_modified", "etag", "both", "none")
CHANGE_AT = 30


def lifetime(directive, validator, file_age, max_age, percent):
    """Return (freshness lifetime in seconds, source)."""
    if directive == "no_store":
        return 0, "not stored"
    if directive == "no_cache":
        return 0, "no-cache asks every time"
    if directive == "max_age":
        return max_age, "explicit max-age"
    if directive == "max_age_0":
        return 0, "explicit max-age=0"
    if validator in ("last_modified", "both"):
        return file_age * percent // 100, "heuristic from Last-Modified"
    return 0, "no lifetime can be computed"


def simulate(directive="none", validator="last_modified", file_age=600, max_age=60, percent=10, interval=20):
    if directive not in DIRECTIVES or validator not in VALIDATORS:
        raise ValueError("unknown directive or validator")
    for name, value, low, high in (("file_age", file_age, 0, 864000), ("max_age", max_age, 1, 3600),
                                   ("percent", percent, 0, 50), ("interval", interval, 5, 120)):
        if not isinstance(value, int) or not low <= value <= high:
            raise ValueError(f"{name} must be an integer from {low} to {high}")
    life, source = lifetime(directive, validator, file_age, max_age, percent)
    stored = None  # (version, time stored, lifetime)
    rows, counts = [], {"full": 0, "not_modified": 0, "reused": 0, "stale": 0}
    for i in range(8):
        now = i * interval
        version = 2 if now >= CHANGE_AT else 1
        if stored and now - stored[1] < stored[2]:
            action, shown = "reused", stored[0]
        elif stored and validator != "none" and stored[0] == version:
            action, shown = "not_modified", version
        else:
            action, shown = "full", version
        if action != "reused" and directive != "no_store":
            age = file_age + now if version == 1 else now - CHANGE_AT
            stored = (version, now, lifetime(directive, validator, age, max_age, percent)[0])
        counts[action] += 1
        counts["stale"] += shown != version
        rows.append([now, action, shown, version])
    return {"lifetime": life, "source": source, **counts, "rows": rows}


def vectors():
    out = []
    for d, v, a, i in itertools.product(DIRECTIVES, VALIDATORS, (0, 600, 86400), (10, 20, 60)):
        p = {"directive": d, "validator": v, "file_age": a, "interval": i}
        r = simulate(**p)
        out.append([p, [r["lifetime"], r["source"], r["full"], r["not_modified"], r["reused"], r["stale"], r["rows"]]])
    return out


def main():
    if "--vectors" in sys.argv:
        print(json.dumps(vectors(), separators=(",", ":")))
        return
    for d, v, a in (("none", "last_modified", 600), ("none", "last_modified", 86400), ("none", "etag", 600), ("none", "none", 600),
                    ("private", "last_modified", 86400), ("no_cache", "last_modified", 86400), ("no_store", "last_modified", 86400),
                    ("max_age", "last_modified", 86400), ("max_age_0", "etag", 86400)):
        r = simulate(d, v, a)
        print(f"{d:10}{v:14}{a:6} lifetime {r['lifetime']:5} full {r['full']} 304 {r['not_modified']} reused {r['reused']} stale {r['stale']} | {r['source']}")


if __name__ == "__main__":
    main()
