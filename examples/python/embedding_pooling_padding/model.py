"""How padding changes a pooled sentence vector. Author: Sandeep Belgavi.

Synthetic token vectors stand in for an encoder's final hidden states. A real encoder that applies the attention
mask gives real tokens the same hidden states with or without padding; what the pad positions hold is not
specified, so this model gives them a fixed junk vector scaled by pad_magnitude. Only the pooling step varies:

  mean_masked             average of real-token vectors (attention-mask weighted)
  mean_unmasked           average over every position, pads included
  first_fixed / last_fixed            position 0 / the last position of the padded row
  first_mask_aware / last_mask_aware  first / last position whose mask is 1

The query is embedded alone (no padding) and inside a batch with one longer partner text; documents are embedded
alone. The same model runs in the browser lab (labs/_shared/daily-20261116-model.js); the site test checks both agree.
Integer arithmetic for the synthetic vectors and one fixed summation order keep the two implementations identical.
"""
from __future__ import annotations

import math

MODEL_VERSION = '2026-11-16.1'
DIM = 6
POOLINGS = ('mean_masked', 'mean_unmasked', 'first_fixed', 'first_mask_aware', 'last_fixed', 'last_mask_aware')
SIDES = ('right', 'left')
QUERIES = {
    'return_window': 'can i return a paperback after thirty days',
    'gift_card': 'gift card balance check',
    'order_status': 'where is my order',
}
DOCS = [
    ('returns', 'returns are accepted within thirty days of delivery'),
    ('price_drop', 'paperback prices often drop after thirty days'),
    ('gift_cards', 'gift card balance can be checked online'),
    ('tracking', 'track your order from the order history page'),
]
FILLER = 'please confirm the delivery address and the payment method used for this order before we continue'.split()
PAD_VECTOR = (2, -1, 1, -2, 9, 3)      # tenths; scaled by pad_magnitude percent
# Topic dimensions: 0 returns, 1 time window, 2 price, 3 gift card, 4 order tracking, 5 other.
LEXICON = {'return': 0, 'returns': 0, 'accepted': 0, 'refund': 0, 'thirty': 1, 'days': 1, 'after': 1, 'within': 1,
           'paperback': 2, 'prices': 2, 'drop': 2, 'often': 2, 'gift': 3, 'card': 3, 'balance': 3, 'check': 3,
           'checked': 3, 'online': 3, 'where': 4, 'order': 4, 'track': 4, 'history': 4, 'page': 4, 'delivery': 4}
LIMITS = ('Synthetic six-dimensional token vectors, not a trained encoder; whitespace tokens, no special tokens. '
          'Real encoders differ in what pad positions hold, so the size of the error is illustrative; '
          'the direction of the effect (batch-dependent vectors with unmasked or fixed-position pooling) is the point. '
          'The token vectors are not contextual, so first- and last-token rankings mean little here; compare alone with in-batch only.')
BASE = {'query': 'return_window', 'pooling': 'mean_unmasked', 'padding_side': 'right', 'partner_tokens': 8,
        'pad_magnitude': 50, 'normalize': 'yes'}
PRESETS = {
    'mean_unmasked_right': {},
    'mean_masked_right': {'pooling': 'mean_masked'},
    'mean_unmasked_short_partner': {'partner_tokens': 4},
    'last_fixed_right': {'pooling': 'last_fixed'},
    'last_mask_aware_right': {'pooling': 'last_mask_aware'},
    'last_fixed_left': {'pooling': 'last_fixed', 'padding_side': 'left'},
    'first_fixed_left': {'pooling': 'first_fixed', 'padding_side': 'left'},
    'first_mask_aware_left': {'pooling': 'first_mask_aware', 'padding_side': 'left'},
    'mean_unmasked_zero_pads': {'pad_magnitude': 0},
    'gift_card_mean_unmasked': {'query': 'gift_card', 'partner_tokens': 12},
}


def r6(x):
    return math.floor(x * 1e6 + 0.5) / 1e6


def tok_vec(tok):
    """A topic weight of 1 for known words (5 for unknown words) plus small deterministic noise from the spelling."""
    out = []
    for k in range(DIM):
        s = 0
        for i, ch in enumerate(tok):
            s += ord(ch) * (k * 7 + 3) + i * 13
        out.append(((s % 29) - 14) / 70)
    out[LEXICON.get(tok, 5)] += 1
    return out


def pooled(vectors, mask, pooling):
    n = len(vectors)
    if pooling in ('mean_masked', 'mean_unmasked'):
        acc = [0.0] * DIM
        cnt = 0
        for v, m in zip(vectors, mask):
            if pooling == 'mean_masked' and not m:
                continue
            for k in range(DIM):
                acc[k] += v[k]
            cnt += 1
        return [a / cnt for a in acc]
    real = [i for i in range(n) if mask[i]]
    idx = {'first_fixed': 0, 'last_fixed': n - 1, 'first_mask_aware': real[0], 'last_mask_aware': real[-1]}[pooling]
    return list(vectors[idx])


def unit(v):
    norm = math.sqrt(sum(x * x for x in v))
    return [x / norm for x in v] if norm else list(v)


def cosine(a, b):
    dot = 0.0
    for x, y in zip(a, b):
        dot += x * y
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(x * x for x in b))
    return dot / (na * nb) if na and nb else 0.0


def embed(tokens, total_len, side, pooling, pad_mag, normalize):
    pads = total_len - len(tokens)
    pad = [c * pad_mag / 1000 for c in PAD_VECTOR]   # pad_mag 100 gives the vector (0.2, -0.1, 0.1, -0.2, 0.9, 0.3)
    vecs = [tok_vec(t) for t in tokens]
    if side == 'right':
        vectors, mask = vecs + [pad] * pads, [1] * len(tokens) + [0] * pads
    else:
        vectors, mask = [pad] * pads + vecs, [0] * pads + [1] * len(tokens)
    v = pooled(vectors, mask, pooling)
    return (unit(v) if normalize else v), pads


def validate(p):
    if p.get('query') not in QUERIES:
        raise ValueError('query must be one of ' + ', '.join(QUERIES))
    if p.get('pooling') not in POOLINGS:
        raise ValueError('pooling must be one of ' + ', '.join(POOLINGS))
    if p.get('padding_side') not in SIDES:
        raise ValueError('padding_side must be right or left')
    if p.get('normalize') not in ('yes', 'no'):
        raise ValueError('normalize must be yes or no')
    for k, lo, hi in (('partner_tokens', 0, 40), ('pad_magnitude', 0, 300)):
        v = p.get(k)
        if not isinstance(v, int) or isinstance(v, bool):
            raise ValueError(k + ' must be a whole number')
        if not lo <= v <= hi:
            raise ValueError(f'{k} must be between {lo} and {hi}')


def run(p):
    validate(p)
    q = QUERIES[p['query']].split()
    partner = [FILLER[i % len(FILLER)] for i in range(len(q) + p['partner_tokens'])]
    total = max(len(q), len(partner))
    norm = p['normalize'] == 'yes'
    alone, _ = embed(q, len(q), p['padding_side'], p['pooling'], p['pad_magnitude'], norm)
    batched, pads = embed(q, total, p['padding_side'], p['pooling'], p['pad_magnitude'], norm)
    docs = []
    for name, text in DOCS:
        dv, _ = embed(text.split(), len(text.split()), p['padding_side'], 'mean_masked', 0, norm)
        docs.append((name, dv))
    rows = []
    for name, dv in docs:
        rows.append({'document': name, 'score_alone': r6(cosine(alone, dv)), 'score_in_batch': r6(cosine(batched, dv))})
    rank_alone = sorted(rows, key=lambda r: (-r['score_alone'], r['document']))
    rank_batch = sorted(rows, key=lambda r: (-r['score_in_batch'], r['document']))
    for r in rows:
        r['rank_alone'] = 1 + [x['document'] for x in rank_alone].index(r['document'])
        r['rank_in_batch'] = 1 + [x['document'] for x in rank_batch].index(r['document'])
    max_diff = 0.0
    for a, b in zip(alone, batched):
        max_diff = max(max_diff, abs(a - b))
    trace = [{'step': 'tokens', 'detail': f'query has {len(q)} tokens; partner has {len(partner)}; batch row length {total}'},
             {'step': 'padding', 'detail': f'{pads} pad positions added on the {p["padding_side"]} of the query row'}]
    real_idx = list(range(pads, pads + len(q))) if p['padding_side'] == 'left' else list(range(len(q)))
    pick = {'first_fixed': 'position 0', 'last_fixed': f'position {total - 1}', 'first_mask_aware': f'position {real_idx[0]}',
            'last_mask_aware': f'position {real_idx[-1]}', 'mean_masked': f'{len(q)} real positions', 'mean_unmasked': f'all {total} positions'}[p['pooling']]
    reads_pad = (p['pooling'] == 'mean_unmasked' and pads > 0) or \
                (p['pooling'] == 'first_fixed' and p['padding_side'] == 'left' and pads > 0) or \
                (p['pooling'] == 'last_fixed' and p['padding_side'] == 'right' and pads > 0)
    trace.append({'step': 'pooling', 'detail': f'{p["pooling"]} reads {pick}' + (' (includes pad positions)' if reads_pad else '')})
    for r in rank_batch:
        trace.append({'step': 'score', 'detail': f'{r["document"]}: alone {r["score_alone"]:.6f} (rank {r["rank_alone"]}), in batch {r["score_in_batch"]:.6f} (rank {r["rank_in_batch"]})'})
    metrics = {'pooling': p['pooling'], 'padding_side': p['padding_side'], 'pad_positions': pads,
               'pad_share': r6(pads / total), 'reads_pad_positions': reads_pad,
               'cosine_alone_vs_batch': r6(cosine(alone, batched)), 'max_abs_component_diff': r6(max_diff),
               'top_document_alone': rank_alone[0]['document'], 'top_document_in_batch': rank_batch[0]['document'],
               'ranking_changed': [x['document'] for x in rank_alone] != [x['document'] for x in rank_batch],
               'batch_invariant': max_diff < 1e-12}
    return {'model_version': MODEL_VERSION, 'metrics': metrics, 'rows': rows, 'trace': trace, 'limits': LIMITS,
            'vectors': {'alone': [r6(x) for x in alone], 'in_batch': [r6(x) for x in batched]}}


def run_preset(name, **over):
    p = dict(BASE)
    p.update(PRESETS[name])
    p.update(over)
    return run(p)
