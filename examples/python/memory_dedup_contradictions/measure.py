"""Measure how a similarity threshold for memory deduplication treats restated and changed facts.
Author: Sandeep Belgavi.

Embeddings come from a local Ollama server (/api/embed), or from embeddings.json, which
holds the vectors recorded on the measurement run, so the tests run offline.
"""
import json
import math
import os
import sys
import urllib.request
from pathlib import Path

from pairs import PAIRS

HERE = Path(__file__).resolve().parent
CACHE = HERE / 'embeddings.json'
# (name in embeddings.json, Ollama model, text prefix). The prefix is the task prefix the
# nomic-embed-text model card gives for grouping texts; all-minilm takes none.
VARIANTS = [('nomic-embed-text', 'nomic-embed-text', ''), ('all-minilm', 'all-minilm', ''),
            ('nomic-embed-text, clustering prefix', 'nomic-embed-text', 'clustering: ')]
MODELS = [v[0] for v in VARIANTS]
THRESHOLDS = [0.80, 0.85, 0.90, 0.95]


def embed_live(model, texts):
    url = os.environ.get('OLLAMA_URL', 'http://127.0.0.1:11434') + '/api/embed'
    req = urllib.request.Request(url, data=json.dumps({'model': model, 'input': texts}).encode(), headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read())['embeddings']


def cosine(a, b):
    dot = 0.0
    na = 0.0
    nb = 0.0
    for x, y in zip(a, b):
        dot += x * y
        na += x * x
        nb += y * y
    return dot / math.sqrt(na * nb)


def vectors(live=False):
    texts = sorted({t for p in PAIRS for t in p[:2]})
    if live or not CACHE.exists():
        data = {name: {t: [round(x, 6) for x in v] for t, v in zip(texts, embed_live(model, [prefix + t for t in texts]))}
                for name, model, prefix in VARIANTS}
        CACHE.write_text(json.dumps(data, separators=(',', ':')), encoding='utf-8', newline='\n')
    return json.loads(CACHE.read_text(encoding='utf-8'))


def scores(model, vec):
    return [(round(cosine(vec[model][a], vec[model][b]), 3), kind, a, b) for a, b, kind in PAIRS]


def table(rows, thresholds=THRESHOLDS):
    """For each threshold: changed facts that would be merged (lost), restated facts kept apart."""
    out = []
    for t in thresholds:
        lost = sum(1 for s, k, *_ in rows if k == 'changed' and s >= t)
        apart = sum(1 for s, k, *_ in rows if k == 'same' and s < t)
        out.append((t, lost, apart))
    return out


def main():
    vec = vectors(live='--live' in sys.argv)
    for m in MODELS:
        rows = scores(m, vec)
        same = [s for s, k, *_ in rows if k == 'same']
        changed = [s for s, k, *_ in rows if k == 'changed']
        print(m, 'restated min %.3f' % min(same), 'changed max %.3f' % max(changed),
              'changed above lowest restated: %d of %d' % (sum(1 for s in changed if s >= min(same)), len(changed)))
        for t, lost, apart in table(rows):
            print('  threshold %.2f: changed facts merged %d of 12, restated facts kept apart %d of 12' % (t, lost, apart))
        for s, k, a, b in sorted(rows, reverse=True)[:4]:
            print('   %.3f %-7s %s | %s' % (s, k, a, b))


if __name__ == '__main__':
    main()
