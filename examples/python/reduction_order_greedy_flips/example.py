"""Author: Sandeep Belgavi. Reduction order changes float32 logits, and near ties flip greedy tokens.

Original teaching example, no model involved. A logit is a dot product of a hidden state and a row of
the output matrix. A GPU kernel may split that sum into a different number of partial sums depending
on batch size or the kernel it picks. This script sums the same float32 products in different orders,
the way a split reduction does, and counts how often the larger of two candidate logits changes.

Synthetic, seeded data only. CPU numpy, so every number here is reproducible on one machine.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

DIM = 4096
SPLITS = (1, 2, 4, 8, 16, 32, 64)


def split_sum(products: np.ndarray, splits: int) -> np.float32:
    """Sum float32 values as `splits` sequential partial sums, then sum the partials sequentially."""
    if products.dtype != np.float32 or products.size % splits:
        raise ValueError('products must be float32 and divisible by splits')
    partials = np.cumsum(products.reshape(splits, -1), axis=1, dtype=np.float32)[:, -1]
    return np.cumsum(partials, dtype=np.float32)[-1]


def logit_spread(seed: int = 7) -> dict:
    rng = np.random.default_rng(seed)
    h = rng.standard_normal(DIM).astype(np.float32)
    w = (rng.standard_normal(DIM) / np.sqrt(DIM)).astype(np.float32)
    products = h * w
    exact = float(np.dot(h.astype(np.float64), w.astype(np.float64)))
    values = {s: float(split_sum(products, s)) for s in SPLITS}
    return {'exact_float64': exact, 'float32_by_splits': values,
            'distinct_float32_values': len(set(values.values())),
            'max_abs_difference': max(values.values()) - min(values.values())}


def greedy_flips(prompts: int = 2000, seed: int = 11, margin_scale: float = 1e-5,
                 splits_a: int = 1, splits_b: int = 8) -> dict:
    """Two candidate tokens per prompt with a tiny true margin; does argmax depend on the split?"""
    rng = np.random.default_rng(seed)
    flips, flipped_margins, margins = 0, [], []
    for _ in range(prompts):
        h = rng.standard_normal(DIM).astype(np.float32)
        w1 = (rng.standard_normal(DIM) / np.sqrt(DIM)).astype(np.float32)
        w2 = (w1 + rng.standard_normal(DIM).astype(np.float32) * np.float32(margin_scale)).astype(np.float32)
        true_margin = float(np.dot(h.astype(np.float64), w1.astype(np.float64) - w2.astype(np.float64)))
        margins.append(abs(true_margin))
        a = split_sum(h * w1, splits_a) > split_sum(h * w2, splits_a)
        b = split_sum(h * w1, splits_b) > split_sum(h * w2, splits_b)
        if a != b:
            flips += 1
            flipped_margins.append(abs(true_margin))
    return {'prompts': prompts, 'flips': flips,
            'largest_flipped_margin': max(flipped_margins) if flipped_margins else 0.0,
            'median_abs_margin': float(np.median(margins))}


def main(argv: list[str]) -> int:
    report = {'numpy': np.__version__, 'spread': logit_spread(),
              'flips_by_margin_scale': {str(s): greedy_flips(margin_scale=s) for s in (1e-8, 1e-7, 1e-6, 1e-5)}}
    print(json.dumps(report, indent=2))
    if '--write-expected' in argv:
        Path(__file__).with_name('expected.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
