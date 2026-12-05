"""Rerun the prefix comparison against a local Ollama server. Author: Sandeep Belgavi."""
import json, math, os, urllib.request
from corpus import DOCS, ALL, QUERIES
from metrics import hit_at_1, mrr

URL = os.environ.get("OLLAMA_URL", "http://localhost:11434") + "/api/embed"


def embed(texts):
    req = urllib.request.Request(URL, data=json.dumps({"model": "nomic-embed-text", "input": texts}).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.load(r)["embeddings"]


def cos(a, b):
    dot = na = nb = 0.0
    for x, y in zip(a, b):
        dot += x * y; na += x * x; nb += y * y
    return dot / math.sqrt(na * nb)


def ranks(docs, query_prefix, doc_prefix):
    ids = list(docs)
    dv = embed([doc_prefix(i) + docs[i] for i in ids])
    qv = embed([query_prefix + q for q, _ in QUERIES])
    out = []
    for (q, gold), v in zip(QUERIES, qv):
        order = [i for _, i in sorted(((cos(v, d), i) for d, i in zip(dv, ids)), reverse=True)]
        out.append(order.index(gold) + 1)
    return out


if __name__ == "__main__":
    P, Q = "search_document: ", "search_query: "
    configs = {"both_prefixed": (DOCS, Q, lambda i: P), "neither": (DOCS, "", lambda i: ""),
               "mixed_gold_prefixed": (ALL, Q, lambda i: "" if i.startswith("X") else P)}
    print(json.dumps({k: {"ranks": r, "hit_at_1": hit_at_1(r), "mrr": mrr(r)} for k, (d, q, p) in configs.items() for r in [ranks(d, q, p)]}, indent=1))
