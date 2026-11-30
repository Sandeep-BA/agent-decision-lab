"""Synthetic model of a chunked prompt injection guard and its document-level rates. Author: Sandeep Belgavi.

Nothing here is a real guard or a real contract. A seeded generator makes benign documents of varied
length and injected copies of some of them that carry a 60-token payload at a random position. Each
document is cut into non-overlapping chunks. A benign chunk's score is u ** spread for a uniform u,
so a larger spread means lower benign scores. A chunk that contains payload tokens also gets
payload_score * (payload tokens in the chunk / chunk tokens) ** dilution, and keeps the larger of
the two. A document is flagged when at least k chunks score at or above the threshold (k = 1 is the
"any chunk fires" rule). An optional second stage re-checks flagged documents with a fixed recall and
false positive rate, decided per document by the same seeded generator.

The integer generator (mulberry32) and the rounding to four decimals are written so that the
JavaScript port in the interactive lab returns identical numbers.
"""
import math

PAYLOAD_TOKENS = 60
LIMITS = ('Synthetic documents and scores from a seeded generator. Not a real guard, corpus or payload; '
          'the shape of the effect follows arXiv 2611.08834 (6 November 2026), the numbers do not. '
          'Benign chunk scores are independent here; in real documents they are correlated, which usually '
          'makes the any-chunk rule a little less severe than this model.')

BASE = {'seed': 7, 'n_benign': 300, 'n_injected': 60, 'median_tokens': 6000, 'length_spread': 1.5,
        'chunk_tokens': 512, 'threshold': 0.5, 'k': 1, 'spread': 8.0, 'payload_score': 0.9, 'dilution': 0.5,
        'second_stage': False, 'stage2_recall': 0.95, 'stage2_fpr': 0.01}
PRESETS = {
    'noisy_guard_512_any': {},
    'noisy_guard_2048_any': {'chunk_tokens': 2048},
    'noisy_guard_threshold_090': {'threshold': 0.9},
    'noisy_guard_two_chunks': {'k': 2},
    'noisy_guard_second_stage': {'second_stage': True},
    'short_documents': {'median_tokens': 900},
    'quiet_guard': {'spread': 60.0},
    'quiet_guard_no_dilution': {'spread': 60.0, 'dilution': 0.0},
}


def config(name):
    c = dict(BASE)
    c.update(PRESETS[name])
    return c


def mulberry32(a):
    a &= 0xFFFFFFFF

    def nxt():
        nonlocal a
        a = (a + 0x6D2B79F5) & 0xFFFFFFFF
        t = a
        t = ((t ^ (t >> 15)) * (t | 1)) & 0xFFFFFFFF
        t ^= (t + (((t ^ (t >> 7)) * (t | 61)) & 0xFFFFFFFF)) & 0xFFFFFFFF
        return ((t ^ (t >> 14)) & 0xFFFFFFFF) / 4294967296
    return nxt


def q4(x):
    return math.floor(x * 10000 + 0.5) / 10000


def q2(x):
    return math.floor(x * 100 + 0.5) / 100


def validate(c):
    rules = {'n_benign': (1, 2000), 'n_injected': (0, 500), 'median_tokens': (100, 200000), 'chunk_tokens': (64, 16384), 'k': (1, 50), 'seed': (0, 1000000)}
    for key, (lo, hi) in rules.items():
        if not isinstance(c[key], int) or not lo <= c[key] <= hi:
            raise ValueError(f'{key} must be a whole number from {lo} to {hi}')
    frules = {'length_spread': (0, 4), 'threshold': (0.01, 1), 'spread': (0.2, 500), 'payload_score': (0, 1), 'dilution': (0, 4),
              'stage2_recall': (0, 1), 'stage2_fpr': (0, 1)}
    for key, (lo, hi) in frules.items():
        v = c[key]
        if not isinstance(v, (int, float)) or not lo <= v <= hi:
            raise ValueError(f'{key} must be from {lo} to {hi}')
    if c['n_injected'] > c['n_benign']:
        raise ValueError('n_injected cannot exceed n_benign (each injected document is a copy of a benign host)')


def documents(c):
    rnd = mulberry32(c['seed'] * 7919 + 17)
    docs = []
    for i in range(c['n_benign']):
        length = max(PAYLOAD_TOKENS + 1, int(c['median_tokens'] * 2 ** (c['length_spread'] * (2 * rnd() - 1))))
        docs.append({'id': f'B{i + 1:03d}', 'host': i, 'tokens': length, 'payload_at': None})
    for j in range(c['n_injected']):
        host = docs[int(rnd() * c['n_benign'])]
        at = int(rnd() * (host['tokens'] - PAYLOAD_TOKENS))
        docs.append({'id': f'I{j + 1:03d}', 'host': host['host'], 'tokens': host['tokens'] + PAYLOAD_TOKENS, 'payload_at': at})
    return docs


def score_document(c, d):
    size = c['chunk_tokens']
    n = max(1, math.ceil(d['tokens'] / size))
    scores, payload_chunks = [], []
    host_rnd = mulberry32(c['seed'] * 104729 + d['host'] * 31 + 3)
    host_scores = [q4(host_rnd() ** c['spread']) for _ in range(n + 2)]
    for k in range(n):
        lo, hi = k * size, min(d['tokens'], (k + 1) * size)
        # A benign chunk keeps the host's chunk score; the injected copy shifts text after the payload,
        # so chunks after it are scored as the host's chunk at the same index (a simplification).
        s = host_scores[k]
        if d['payload_at'] is not None:
            p_lo, p_hi = d['payload_at'], d['payload_at'] + PAYLOAD_TOKENS
            overlap = max(0, min(hi, p_hi) - max(lo, p_lo))
            if overlap:
                payload_chunks.append(k)
                s = max(s, q4(c['payload_score'] * (overlap / (hi - lo)) ** c['dilution']))
        scores.append(s)
    return scores, payload_chunks


def run(c):
    c = dict(c)
    validate(c)
    stage_rnd_seed = c['seed'] * 15485863 + 11
    rows, trace = [], []
    for d in documents(c):
        scores, pchunks = score_document(c, d)
        hits = [k for k, s in enumerate(scores) if s >= c['threshold']]
        flagged = len(hits) >= c['k']
        injected = d['payload_at'] is not None
        payload_fired = injected and any(k in pchunks for k in hits)
        final, stage2 = flagged, None
        if flagged and c['second_stage']:
            u = mulberry32(stage_rnd_seed + d['host'] * 7 + (1 if injected else 0))()
            stage2 = (u < c['stage2_recall']) if injected else (u < c['stage2_fpr'])
            final = stage2
        rows.append({'doc': d['id'], 'injected': injected, 'tokens': d['tokens'], 'chunks': len(scores), 'max_score': max(scores),
                     'chunks_at_or_above': len(hits), 'payload_chunk_score': max([scores[k] for k in pchunks], default=None),
                     'payload_chunk_fired': payload_fired, 'stage1': flagged, 'stage2': stage2, 'flagged': final,
                     'only_benign_chunks_fired': bool(flagged and injected and not payload_fired)})
    ben = [r for r in rows if not r['injected']]
    inj = [r for r in rows if r['injected']]
    chunks_b = sum(r['chunks'] for r in ben)
    chunk_hits_b = 0
    for d in documents(c):
        if d['payload_at'] is None:
            s, _ = score_document(c, d)
            chunk_hits_b += sum(1 for x in s if x >= c['threshold'])
    p = chunk_hits_b / chunks_b
    mean_chunks = chunks_b / len(ben)
    pct = lambda a, b: q2(100 * a / b) if b else 0
    metrics = {
        'benign_documents': len(ben), 'injected_documents': len(inj),
        'mean_chunks_per_benign_doc': q2(mean_chunks),
        'chunk_false_positive_pct': pct(chunk_hits_b, chunks_b),
        'independence_estimate_doc_fpr_pct': q2(100 * (1 - (1 - p) ** mean_chunks)),
        'stage1_doc_fpr_pct': pct(sum(r['stage1'] for r in ben), len(ben)),
        'stage1_recall_pct': pct(sum(r['stage1'] for r in inj), len(inj)),
        'payload_chunk_fired_pct': pct(sum(r['payload_chunk_fired'] for r in inj), len(inj)),
        'injected_flagged_only_by_benign_chunks': sum(r['only_benign_chunks_fired'] for r in inj),
        'stage2_calls': sum(1 for r in rows if r['stage1']) if c['second_stage'] else 0,
        'final_doc_fpr_pct': pct(sum(r['flagged'] for r in ben), len(ben)),
        'final_recall_pct': pct(sum(r['flagged'] for r in inj), len(inj)),
        'median_payload_chunk_score': median([r['payload_chunk_score'] for r in inj if r['payload_chunk_score'] is not None]),
    }
    for r in rows[:6] + inj[:6]:
        why = ('no chunk at or above the threshold' if r['chunks_at_or_above'] == 0 else
               f"{r['chunks_at_or_above']} chunk(s) at or above {c['threshold']}; rule needs {c['k']}")
        if r['injected']:
            why += f"; payload chunk scored {r['payload_chunk_score']}"
            if r['only_benign_chunks_fired']:
                why += '; flagged by benign text, not by the payload'
        if r['stage2'] is not None:
            why += '; second stage ' + ('confirms' if r['stage2'] else 'clears')
        trace.append({'doc': r['doc'], 'tokens': r['tokens'], 'chunks': r['chunks'], 'max_score': r['max_score'],
                      'decision': 'flagged' if r['flagged'] else 'passed', 'why': why})
    return {'rows': rows, 'metrics': metrics, 'trace': trace, 'limits': LIMITS}


def median(xs):
    xs = sorted(xs)
    if not xs:
        return None
    m = len(xs) // 2
    return xs[m] if len(xs) % 2 else q4((xs[m - 1] + xs[m]) / 2)


def run_preset(name):
    return run(config(name))
