"""Cut a sparse query to its largest weights and compare with the exact answer. Author: Sandeep Belgavi.

The corpus is synthetic and made of integers, so the interactive lab reproduces it exactly in JavaScript.
"""
from __future__ import annotations


def stream(seed: int):
    """mulberry32: the same 32-bit integer sequence in Python and JavaScript."""
    a = seed & 0xFFFFFFFF
    while True:
        a = (a + 0x6D2B79F5) & 0xFFFFFFFF
        t = ((a ^ (a >> 15)) * (a | 1)) & 0xFFFFFFFF
        t ^= (t + (((t ^ (t >> 7)) * (t | 61)) & 0xFFFFFFFF)) & 0xFFFFFFFF
        yield (t ^ (t >> 14)) & 0xFFFFFFFF


def weights(length: int, half: int) -> list[int]:
    """Weight by rank: 1000 at the top, halving every `half` ranks, never below 1. half=0 means all equal."""
    return [1000 if half == 0 else max(1, int(1000 * 2 ** (-r / half) + 0.5)) for r in range(length)]


def vector(rnd, topic: int, topics: int, vocab: int, length: int, half: int) -> dict[int, int]:
    """Distinct terms; two in three come from the topic's own part of the vocabulary."""
    span, out = vocab // topics, {}
    for w in weights(length, half):
        while True:
            r = next(rnd)
            term = topic * span + (r >> 2) % span if r % 3 else (r >> 2) % vocab
            if term not in out:
                break
        out[term] = w
    return out


def corpus(docs=600, vocab=1200, topics=20, doc_terms=40, half=8, seed=22):
    rnd = stream(seed)
    return [vector(rnd, i % topics, topics, vocab, doc_terms, half) for i in range(docs)]


def queries(count=40, vocab=1200, topics=20, terms=30, half=8, seed=23):
    rnd = stream(seed)
    return [vector(rnd, i % topics, topics, vocab, terms, half) for i in range(count)]


def index(docs):
    post: dict[int, list[tuple[int, int]]] = {}
    for i, d in enumerate(docs):
        for t, w in d.items():
            post.setdefault(t, []).append((i, w))
    return post


def cut(query: dict[int, int], keep: int) -> dict[int, int]:
    """The `keep` largest absolute weights; ties go to the smaller term id."""
    return dict(sorted(query.items(), key=lambda x: (-abs(x[1]), x[0]))[:keep])


def search(post, query, k):
    """Exact top-k by dot product; ties go to the smaller document id. Also returns the postings read."""
    score, read = {}, 0
    for t, w in query.items():
        for i, d in post.get(t, ()):
            score[i] = score.get(i, 0) + w * d
            read += 1
    return sorted(score.items(), key=lambda x: (-x[1], x[0]))[:k], read


def bound(post, query, kept):
    """The largest score that the dropped terms could add to any one document."""
    return sum(w * max((d for _, d in post.get(t, ())), default=0) for t, w in query.items() if t not in kept)


def evaluate(docs, qs, keep, k=10):
    post = index(docs)
    recalls, full, less, proven, first = [], 0, 0, 0, 0
    for q in qs:
        exact, r1 = search(post, q, k)
        small = cut(q, keep)
        top, r2 = search(post, small, k + 1)
        got = [i for i, _ in top[:k]]
        want = [i for i, _ in exact]
        recalls.append(len(set(got) & set(want)))
        first += bool(got) and bool(want) and got[0] == want[0]
        full, less = full + r1, less + r2
        gap = top[k - 1][1] - top[k][1] if len(top) > k else 0
        proven += len(small) == len(q) or gap > bound(post, q, small)
    n = len(qs)
    return {"keep": keep, "recall": sum(recalls) / (n * k), "worst": min(recalls) / k, "perfect": sum(r == k for r in recalls),
            "first": first, "proven": proven, "queries": n, "postings_full": full, "postings_cut": less}


if __name__ == "__main__":
    docs = corpus()
    for label, half in (("steep weights, half every 4 ranks", 4), ("medium, half every 8", 8), ("flat, all equal", 0)):
        print(label)
        for terms in (10, 30):
            qs = queries(terms=terms, half=half)
            for keep in (4, 8, 12, 16, 24):
                if keep >= terms:
                    continue
                r = evaluate(docs, qs, keep)
                print(f"  query terms {terms:3} keep {keep:3}: recall@10 {r['recall']:.3f}, worst {r['worst']:.1f}, "
                      f"unchanged top 10 {r['perfect']}/{r['queries']}, same first {r['first']}, proven {r['proven']}, "
                      f"postings {r['postings_cut']}/{r['postings_full']} = {r['postings_cut'] / r['postings_full']:.2f}")
