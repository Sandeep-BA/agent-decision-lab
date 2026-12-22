"""Compare max_sparse_dims on a live Qdrant 1.21 with the exact Python scorer. Author: Sandeep Belgavi.

    QDRANT_URL=http://127.0.0.1:6333 python qdrant_check.py
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

from cut import corpus, cut, index, queries, search

BASE = os.environ.get("QDRANT_URL", "http://127.0.0.1:6333")


def call(method: str, path: str, body=None):
    req = urllib.request.Request(BASE + path, method=method, data=None if body is None else json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def sparse(v: dict[int, int]) -> dict:
    return {"indices": list(v), "values": [float(w) for w in v.values()]}


def main() -> None:
    print("Qdrant", call("GET", "/")[1]["version"])
    docs = corpus()
    call("DELETE", "/collections/sparse_cut")
    call("PUT", "/collections/sparse_cut", {"vectors": {}, "sparse_vectors": {"text": {}}})
    call("PUT", "/collections/sparse_cut/points?wait=true",
         {"points": [{"id": i, "vector": {"text": sparse(d)}, "payload": {}} for i, d in enumerate(docs)]})
    post = index(docs)

    def ask(q, **params):
        return call("POST", "/collections/sparse_cut/points/query", {"query": sparse(q), "using": "text", "limit": 10, "params": params})

    for keep in (4, 8, 16, None):
        same = total = 0
        for half in (4, 8):
            for q in queries(half=half):
                want = [float(s) for _, s in search(post, cut(q, keep) if keep else q, 10)[0]]
                body = ask(q, **({"max_sparse_dims": keep} if keep else {}))[1]
                same += [p["score"] for p in body["result"]["points"]] == want
                total += 1
        print(f"max_sparse_dims {keep}: same ten scores as the Python scorer in {same} of {total} queries")
    q = queries()[0]
    for params in ({"max_sparse_dims": 4, "exact": True}, {"max_sparse_dims": 0}):
        status, body = ask(q, **params)
        print(params, "->", status, body["status"]["error"] if status != 200 else "ok")
    call("DELETE", "/collections/sparse_cut")


if __name__ == "__main__":
    main()
