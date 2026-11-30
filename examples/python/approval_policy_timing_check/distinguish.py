"""Measure whether a configuration setting can be told apart from timing on your own runtime.

Author: Sandeep Belgavi. Original teaching example; synthetic timings, no GPU is used.

PolicySniff (arXiv 2611.16158, 12 November 2026) showed that a co-resident process timing its own
GPU kernels could tell which approval setting an agent ran under. You cannot fix a side channel
you have not measured. This file takes labelled timing samples (setting, duration in ms) for the
same task under two settings, as you would collect them on your serving stack, and reports the
balanced accuracy of a simple leave-one-out nearest-mean classifier. Near 50 percent means this
simple test cannot separate the settings; it does not prove that no stronger attack can.
The synthetic samples here only exercise the code.
"""
from __future__ import annotations

import random
import statistics


def synthetic(n_per_setting: int, effect_ms: float, noise_ms: float, seed: int) -> list:
    rng = random.Random(seed)
    out = []
    for setting, shift in (('ask_first', effect_ms), ('act_directly', 0.0)):
        for _ in range(n_per_setting):
            out.append((setting, 40.0 + shift + rng.gauss(0, noise_ms)))
    return out


def balanced_accuracy(samples: list) -> float:
    """Leave-one-out nearest class mean, averaged per class so unequal counts do not inflate it."""
    labels = sorted({s for s, _ in samples})
    assert len(labels) == 2, 'need exactly two settings'
    by = {l: [d for s, d in samples if s == l] for l in labels}
    correct = {l: 0 for l in labels}
    for setting, d in samples:
        means = {}
        for l in labels:
            xs = list(by[l])
            if l == setting:
                xs.remove(d)
            means[l] = statistics.fmean(xs)
        guess = min(labels, key=lambda l: (abs(d - means[l]), l))
        correct[setting] += guess == setting
    return round(sum(correct[l] / len(by[l]) for l in labels) / 2, 3)


def run() -> list:
    rows = []
    for effect in (0.0, 0.5, 1.0, 2.0, 4.0):
        for n in (20, 200):
            rows.append({'effect_ms': effect, 'noise_ms': 2.0, 'samples_per_setting': n,
                         'balanced_accuracy': balanced_accuracy(synthetic(n, effect, 2.0, seed=12))})
    return rows
