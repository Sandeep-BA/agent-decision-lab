"""What torch.load does with each fixture, by default and with weights_only=False. Author: Sandeep Belgavi.

Only run this on files you created yourself: weights_only=False executes pickles.
"""
import sys
import warnings
from pathlib import Path

import torch

warnings.simplefilter('ignore')
print('torch', torch.__version__)
for p in sorted(Path(sys.argv[1]).iterdir()):
    cells = []
    for kw in ({}, {'weights_only': False}):
        try:
            cells.append('loads ' + type(torch.load(p, **kw)).__name__)
        except Exception as e:
            cells.append(type(e).__name__)
    print(f'{p.name:24}{cells[0]:28}{cells[1]}')
