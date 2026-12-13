"""Gradient seen at each optimizer step by Trainer, with a sized and an unsized (iterable) dataset.

Author: Sandeep Belgavi. Original teaching code. CPU only, a synthetic one-parameter model,
no downloads. Every batch contributes the same gradient, so a correctly stepped accumulation
window always shows the same value at the optimizer.

    python grad_probe.py            # all recorded configurations, JSON to stdout
    python grad_probe.py 10 4 6     # one configuration: batches per pass, accumulation, max_steps
"""
import contextlib
import importlib.metadata as md
import json
import sys
import tempfile
import warnings

import torch
from torch import nn
from torch.utils.data import Dataset, IterableDataset
from transformers import Trainer, TrainerCallback, TrainingArguments

warnings.filterwarnings('ignore')
CONFIGS = [(10, 4, 6), (10, 3, 8), (7, 2, 7), (9, 4, 5), (12, 5, 6)]


class Sized(Dataset):
    def __init__(self, n):
        self.n = n

    def __len__(self):
        return self.n

    def __getitem__(self, i):
        return {'x': torch.ones(1)}


class Streamed(IterableDataset):
    def __init__(self, n):
        self.n = n

    def __iter__(self):
        for _ in range(self.n):
            yield {'x': torch.ones(1)}


class OneWeight(nn.Module):
    def __init__(self):
        super().__init__()
        self.w = nn.Parameter(torch.zeros(1))

    def forward(self, x):
        return {'loss': (self.w * x).mean()}   # every batch contributes the same gradient


class Grads(TrainerCallback):
    def __init__(self):
        self.seen = []

    def on_pre_optimizer_step(self, args, state, control, model=None, **kw):
        self.seen.append(round(model.w.grad.item(), 4))


def run(dataset, accum, max_steps):
    cb = Grads()
    args = TrainingArguments(tempfile.mkdtemp(), per_device_train_batch_size=1, gradient_accumulation_steps=accum,
                             max_steps=max_steps, max_grad_norm=0.0, report_to='none', save_strategy='no',
                             disable_tqdm=True, logging_strategy='no', use_cpu=True)
    with contextlib.redirect_stdout(sys.stderr):   # Trainer prints a run summary; keep stdout JSON only
        Trainer(OneWeight(), args, train_dataset=dataset, callbacks=[cb]).train()
    return cb.seen


def probe(n, k, steps):
    return {'batches_per_pass': n, 'accum': k, 'max_steps': steps,
            'sized': run(Sized(n), k, steps), 'iterable': run(Streamed(n), k, steps)}


def main(argv):
    configs = [tuple(int(a) for a in argv[:3])] if len(argv) >= 3 else CONFIGS
    out = {'transformers': md.version('transformers'), 'torch': md.version('torch'),
           'accelerate': md.version('accelerate'), 'runs': [probe(*c) for c in configs]}
    print(json.dumps(out, indent=2))
    return out


if __name__ == '__main__':
    main(sys.argv[1:])
