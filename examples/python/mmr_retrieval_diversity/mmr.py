"""Maximal Marginal Relevance (Carbonell and Goldstein, 1998) over synthetic vectors.

Author: Sandeep Belgavi. Companion to *Maximal Marginal Relevance in Retrieval: What lambda Trades Away*.
score(d) = lambda * sim(query, d) - (1 - lambda) * max(sim(d, s) for s already selected). Standard library only.
The 5-dimensional vectors are hand-made so each axis means one topic; real embeddings are not this clean.
"""
import math

# axes: [refund timing, refund method, damaged book return, gift card, shipping]
CHUNKS = {
    'refund-days-a':   ('Refunds reach the card in 5-7 business days.', [0.95, 0.20, 0.05, 0.00, 0.00]),
    'refund-days-b':   ('Card refunds take five to seven business days to appear.', [0.94, 0.22, 0.04, 0.02, 0.00]),
    'refund-days-c':   ('Expect the refund on your card within a week.', [0.93, 0.18, 0.06, 0.00, 0.00]),
    'refund-method':   ('Refunds go back to the original payment method only.', [0.55, 0.83, 0.03, 0.05, 0.00]),
    'refund-giftcard': ('Gift card purchases are refunded as store credit.', [0.45, 0.40, 0.00, 0.80, 0.00]),
    'damaged-return':  ('Damaged books can be returned within 30 days with a photo.', [0.35, 0.05, 0.93, 0.00, 0.00]),
    'shipping-hours':  ('The warehouse ships orders Monday to Saturday.', [0.05, 0.02, 0.10, 0.01, 0.95]),
}
QUERY = [0.85, 0.45, 0.25, 0.15, 0.00]  # Jenya asks, in CASE-1701: "when and how do I get my refund for a damaged book?"


def cos(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    return dot / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)))


def mmr(query, chunks, k=3, lam=0.5, fetch_k=None):
    """Return (picked ids, trace). fetch_k limits the candidate pool to the top fetch_k by relevance first."""
    if not 0.0 <= lam <= 1.0:
        raise ValueError('lambda must be between 0 and 1')
    rel = {cid: cos(query, v) for cid, (_, v) in chunks.items()}
    pool = sorted(rel, key=lambda c: (-rel[c], c))[:fetch_k or len(rel)]
    picked, trace = [], []
    while pool and len(picked) < k:
        best = None
        for c in pool:
            red = max((cos(chunks[c][1], chunks[s][1]) for s in picked), default=0.0)
            score = lam * rel[c] - (1 - lam) * red
            if best is None or score > best[1] + 1e-12:
                best = (c, score, red)
        c, score, red = best
        picked.append(c)
        pool.remove(c)
        trace.append({'pick': c, 'relevance': round(rel[c], 4), 'redundancy': round(red, 4), 'score': round(score, 4)})
    return picked, trace


def coverage(picked):
    """Distinct topics covered, counting an axis when a picked chunk's weight on it is >= 0.5."""
    return sorted({i for c in picked for i, w in enumerate(CHUNKS[c][1]) if w >= 0.5})


if __name__ == '__main__':
    for lam in (1.0, 0.9, 0.7, 0.5, 0.3, 0.0):
        picked, _ = mmr(QUERY, CHUNKS, k=3, lam=lam)
        print(f'lambda={lam:<4} picks={picked} topics={coverage(picked)}')
    picked, _ = mmr(QUERY, CHUNKS, k=3, lam=0.5, fetch_k=3)
    print(f'lambda=0.5 fetch_k=3 picks={picked} topics={coverage(picked)}')
    _, trace = mmr(QUERY, CHUNKS, k=3, lam=0.5)
    for row in trace:
        print(' ', row)
