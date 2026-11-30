"""Near-duplicate chunks crowd the top-k: shingle dedup at ingestion versus MMR at query time.

Author: Sandeep Belgavi. Companion to https://aicassindra.com/blogs/ai/rag_near_duplicate_chunks_topk.html
Retrieval uses TF-IDF cosine similarity from the standard library as a stand-in for an embedding model,
so results are deterministic and need no download. The mechanism (copies score alike, so they arrive
together) is the same with dense embeddings; the exact scores are not.
Corpus: synthetic Belgavi's Book Store help-desk articles in fixtures.json. Each chunk lists the facts it states.
"""
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

WORD = re.compile(r"[a-z0-9]+")


def tokens(text):
    return WORD.findall(text.lower())


def shingles(text, n=5):
    t = tokens(text)
    return {tuple(t[i:i + n]) for i in range(max(1, len(t) - n + 1))}


def jaccard(a, b):
    return len(a & b) / len(a | b) if a | b else 1.0


def dedup(chunks, threshold=0.8):
    """Keep the first chunk of each near-duplicate group (5-word shingles, Jaccard >= threshold)."""
    kept, sh = [], []
    for c in chunks:
        s = shingles(c["text"])
        if any(jaccard(s, k) >= threshold for k in sh):
            continue
        kept.append(c)
        sh.append(s)
    return kept


class Index:
    def __init__(self, chunks):
        self.chunks = chunks
        df = Counter(w for c in chunks for w in set(tokens(c["text"])))
        n = len(chunks)
        self.idf = {w: math.log((1 + n) / (1 + d)) + 1 for w, d in df.items()}
        self.vecs = [self.vec(c["text"]) for c in chunks]

    def vec(self, text):
        tf = Counter(tokens(text))
        v = {w: c * self.idf.get(w, 0.0) for w, c in tf.items()}
        norm = math.sqrt(sum(x * x for x in v.values())) or 1.0
        return {w: x / norm for w, x in v.items()}

    @staticmethod
    def cos(a, b):
        return sum(x * b.get(w, 0.0) for w, x in a.items())

    def search(self, query, k, mode="plain", lam=0.5, per_doc=None):
        q = self.vec(query)
        scored = sorted(((self.cos(q, v), i) for i, v in enumerate(self.vecs)), key=lambda t: (-t[0], t[1]))
        if mode == "plain":
            picked, per = [], Counter()
            for s, i in scored:
                doc = self.chunks[i]["doc"]
                if per_doc and per[doc] >= per_doc:
                    continue
                picked.append(i)
                per[doc] += 1
                if len(picked) == k:
                    break
            return picked
        if mode == "mmr":
            rel = {i: s for s, i in scored}
            picked, pool = [], [i for _, i in scored[: max(k * 4, 20)]]
            while pool and len(picked) < k:
                best = max(pool, key=lambda i: (lam * rel[i] - (1 - lam) * max((self.cos(self.vecs[i], self.vecs[j]) for j in picked), default=0.0), -i))
                picked.append(best)
                pool.remove(best)
            return picked
        raise ValueError("mode must be plain or mmr")


def evaluate(chunks, query, k, needed, **kw):
    idx = Index(chunks)
    ids = idx.search(query, k, **kw)
    facts = set()
    for i in ids:
        facts |= set(chunks[i]["facts"])
    seen, copies = set(), 0
    for i in ids:
        key = chunks[i]["group"]
        copies += key in seen
        seen.add(key)
    return {"top_k": [chunks[i]["id"] for i in ids], "facts_covered": len(facts & set(needed)),
            "facts_needed": len(needed), "slots_spent_on_copies": copies}


def main():
    fx = json.loads(Path(__file__).with_name("fixtures.json").read_text(encoding="utf-8"))
    chunks, q, k, need = fx["chunks"], fx["query"], fx["k"], fx["facts_needed"]
    out = {
        "plain": evaluate(chunks, q, k, need),
        "per_document_cap_1": evaluate(chunks, q, k, need, per_doc=1),
        "mmr_lambda_0.5": evaluate(chunks, q, k, need, mode="mmr", lam=0.5),
        "mmr_lambda_0.9": evaluate(chunks, q, k, need, mode="mmr", lam=0.9),
        "dedup_then_plain": evaluate(dedup(chunks), q, k, need),
        "dedup_0.6_then_plain": evaluate(dedup(chunks, 0.6), q, k, need),
        "chunks_kept_by_threshold": {str(t): len(dedup(chunks, t)) for t in (0.9, 0.8, 0.6)},
        "jaccard_edited_copy": round(jaccard(shingles(chunks[0]["text"]), shingles(chunks[1]["text"])), 3),
    }
    json.dump(out, sys.stdout, indent=2)
    print()


if __name__ == "__main__":
    main()
