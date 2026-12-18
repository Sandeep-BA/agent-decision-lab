"""A toy: which calibration tokens build the GPTQ Hessian, and what that does to output error.

Author: Sandeep Belgavi. Companion to the aicassindra.com guide on llm-compressor 0.16 token-masked calibration.

This is a numpy toy, not llm-compressor and not a language model. One linear layer is quantized to 3-bit
weights with a textbook GPTQ loop (Frantar et al., 2022): column by column, with the error of each quantized
column spread over the remaining columns through the inverse Hessian H = 2 X X^T of the calibration inputs.
Synthetic token activations come in three kinds per sequence:
  * position 0, a "BOS" token with a few very large channels (an attention-sink-like outlier),
  * prompt tokens, which lie near one random 12-dimensional subspace of the 64 input channels,
  * response tokens, which lie near a different random 12-dimensional subspace.
Three calibration masks are compared: all tokens, response tokens only, and response tokens plus BOS. The
error is measured on held-out tokens of each kind. Only the direction of the effects is meaningful.
"""
from __future__ import annotations

import argparse
import json

import numpy as np

D_IN, D_OUT, SEQ, PROMPT = 64, 48, 32, 16
BITS = 3
RANK = 12
NOISE = 0.05


def subspaces(rng: np.random.Generator) -> dict:
    """Prompt and response activations each live near their own random RANK-dimensional subspace."""
    return {k: np.linalg.qr(rng.normal(size=(D_IN, RANK)))[0] * 4.0 for k in ('prompt', 'response')}


def tokens(rng: np.random.Generator, n_seq: int, basis: dict) -> tuple[np.ndarray, np.ndarray]:
    """Returns activations [n_seq*SEQ, D_IN] and a kind label per token (0 bos, 1 prompt, 2 response)."""
    xs, kinds = [], []
    for _ in range(n_seq):
        for pos in range(SEQ):
            x = rng.normal(0.0, NOISE, D_IN)
            if pos == 0:
                x[:4] += rng.normal(25.0, 2.0, 4)       # massive channels on the first token
                kind = 0
            elif pos < PROMPT:
                x += basis['prompt'] @ rng.normal(0.0, 1.0, RANK)
                kind = 1
            else:
                x += basis['response'] @ rng.normal(0.0, 1.0, RANK)
                kind = 2
            xs.append(x)
            kinds.append(kind)
    return np.array(xs), np.array(kinds)


def quantize_row_grid(w: np.ndarray, scale: np.ndarray) -> np.ndarray:
    qmax = 2 ** (BITS - 1) - 1
    return np.clip(np.round(w / scale), -qmax - 1, qmax) * scale


def gptq(W: np.ndarray, X: np.ndarray, damp: float = 0.01) -> np.ndarray:
    """W is [D_OUT, D_IN]; X is [tokens, D_IN]. Returns the quantized weights."""
    W = W.copy()
    H = 2.0 * X.T @ X
    H += damp * np.mean(np.diag(H)) * np.eye(D_IN)
    Hinv = np.linalg.cholesky(np.linalg.inv(H)).T     # upper Cholesky factor of H^-1
    scale = np.max(np.abs(W), axis=1) / (2 ** (BITS - 1) - 1)
    Q = np.zeros_like(W)
    for i in range(D_IN):
        q = quantize_row_grid(W[:, i], scale)
        Q[:, i] = q
        err = (W[:, i] - q) / Hinv[i, i]
        W[:, i + 1:] -= np.outer(err, Hinv[i, i + 1:])
    return Q


def rel_error(W: np.ndarray, Q: np.ndarray, X: np.ndarray) -> float:
    ref = X @ W.T
    return float(np.sum((X @ (W - Q).T) ** 2) / np.sum(ref ** 2))


KINDS = ('bos', 'prompt', 'response')


def run(seed: int = 7) -> dict:
    rng = np.random.default_rng(seed)
    W = rng.normal(0.0, 0.2, (D_OUT, D_IN))
    basis = subspaces(rng)
    Xc, kc = tokens(rng, 24, basis)      # calibration
    Xe, ke = tokens(rng, 24, basis)      # held-out evaluation
    masks = {'all_tokens': kc >= 0, 'response_only': kc == 2, 'response_plus_bos': (kc == 2) | (kc == 0)}
    out = {}
    for name, m in masks.items():
        Q = gptq(W, Xc[m])
        out[name] = {k: round(rel_error(W, Q, Xe[ke == i]), 5) for i, k in enumerate(KINDS)}
        out[name]['calibration_tokens'] = int(m.sum())
    rtn = quantize_row_grid(W, np.max(np.abs(W), axis=1, keepdims=True) / (2 ** (BITS - 1) - 1))
    out['round_to_nearest'] = {k: round(rel_error(W, rtn, Xe[ke == i]), 5) for i, k in enumerate(KINDS)}
    out['round_to_nearest']['calibration_tokens'] = 0
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--json', action='store_true')
    ap.add_argument('--seed', type=int, default=7)
    args = ap.parse_args()
    res = run(args.seed)
    if args.json:
        print(json.dumps(res, indent=1))
        return
    print(f'numpy {np.__version__}; {BITS}-bit weights; seed {args.seed}; relative output error on held-out tokens (lower is better)')
    for name, r in res.items():
        print(f"{name:<18} tokens={r['calibration_tokens']:<4} bos={r['bos']:.5f} prompt={r['prompt']:.5f} response={r['response']:.5f}")


if __name__ == '__main__':
    main()
