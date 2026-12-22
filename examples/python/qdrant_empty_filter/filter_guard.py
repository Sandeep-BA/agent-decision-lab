"""Find delete filters that match every point before Qdrant runs them. Author: Sandeep Belgavi.

`matches_all(filter)` is a pure check for REST filters that are true for every point. `guarded_delete` counts
first and refuses a delete that is larger than the caller expected. The probe compares servers.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

CATEGORY = {"key": "category", "match": {"value": "returns"}}
FILTERS = {
    "min_should, no conditions, count 0": {"min_should": {"conditions": [], "min_count": 0}},
    "min_should, one condition, count 0": {"min_should": {"conditions": [CATEGORY], "min_count": 0}},
    "same, nested in must": {"must": [{"min_should": {"conditions": [], "min_count": 0}}]},
    "empty filter object": {},
    "must with an empty list": {"must": []},
    "must_not any of an empty list": {"must_not": [{"key": "category", "match": {"any": []}}]},
    "must any of an empty list": {"must": [{"key": "category", "match": {"any": []}}]},
    "one real condition": {"must": [CATEGORY]},
}


def always(cond: dict) -> bool | None:
    """True or False if the condition has the same answer for every point, None if it depends on the point."""
    if cond.keys() & {"must", "should", "must_not", "min_should"} or not cond:
        return _filter(cond)
    if "has_id" in cond:
        return None if cond["has_id"] else False
    match = cond.get("match")
    if isinstance(match, dict) and match.get("any") == []:
        return False
    return None


def _as_list(value) -> list:
    return [] if value is None else value if isinstance(value, list) else [value]


def _filter(f: dict) -> bool | None:
    parts: list[bool | None] = [always(c) for c in _as_list(f.get("must"))]
    parts += [None if (v := always(c)) is None else not v for c in _as_list(f.get("must_not"))]
    should = [always(c) for c in _as_list(f.get("should"))]
    if should:
        parts.append(True if True in should else False if all(v is False for v in should) else None)
    if f.get("min_should") is not None:
        got = [always(c) for c in f["min_should"].get("conditions", [])]
        need = f["min_should"].get("min_count", 0)
        sure, possible = got.count(True), len(got) - got.count(False)
        parts.append(True if sure >= need else False if possible < need else None)
    return False if False in parts else None if None in parts else True


def matches_all(f: dict) -> bool:
    return _filter(f) is True


def call(base: str, method: str, path: str, body=None):
    req = urllib.request.Request(base + path, method=method, data=None if body is None else json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def count(base: str, name: str, f: dict | None = None) -> int:
    status, body = call(base, "POST", f"/collections/{name}/points/count", {"exact": True, **({"filter": f} if f is not None else {})})
    if status != 200:
        raise ValueError(body["status"]["error"])
    return body["result"]["count"]


def guarded_delete(base: str, name: str, f: dict, at_most: int) -> int:
    """Delete by filter only if it cannot match everything and hits at most `at_most` points right now."""
    if matches_all(f):
        raise ValueError("refused: this filter matches every point")
    hits = count(base, name, f)
    if hits > at_most:
        raise ValueError(f"refused: {hits} points match, at most {at_most} expected")
    status, body = call(base, "POST", f"/collections/{name}/points/delete?wait=true", {"filter": f})
    if status != 200:
        raise ValueError(body["status"]["error"])
    return hits


def seed(base: str, name: str) -> None:
    call(base, "DELETE", f"/collections/{name}")
    call(base, "PUT", f"/collections/{name}", {"vectors": {"size": 4, "distance": "Dot"}})
    points = [{"id": i, "vector": [i, 1, 0, 0], "payload": {"category": ["returns", "orders"][i % 5 > 0]}} for i in range(1, 11)]
    call(base, "PUT", f"/collections/{name}/points?wait=true", {"points": points})


def probe(base: str, name: str = "filter_demo") -> dict:
    out = {}
    for label, f in FILTERS.items():
        seed(base, name)
        query = call(base, "POST", f"/collections/{name}/points/query", {"query": [1, 0, 0, 0], "filter": f, "limit": 20})[0]
        delete = call(base, "POST", f"/collections/{name}/points/delete?wait=true", {"filter": f})[0]
        left = count(base, name)
        seed(base, name)
        batch = call(base, "POST", f"/collections/{name}/points/batch?wait=true", {"operations": [{"delete": {"filter": f}}]})[0]
        out[label] = {"query": query, "delete": delete, "left": left, "batch": batch, "batch_left": count(base, name), "guard": matches_all(f)}
    call(base, "DELETE", f"/collections/{name}")
    return out


if __name__ == "__main__":
    for base in os.environ.get("QDRANT_URLS", "http://127.0.0.1:6333").split(","):
        print("Qdrant", call(base, "GET", "/")[1]["version"], "- 10 points before every delete")
        print(f"  {'filter':36} query  delete  left  batch  left  guard says")
        for label, r in probe(base).items():
            print(f"  {label:36} {r['query']}    {r['delete']}     {r['left']:>2}    {r['batch']}    {r['batch_left']:>2}    {'matches all' if r['guard'] else 'selective'}")
