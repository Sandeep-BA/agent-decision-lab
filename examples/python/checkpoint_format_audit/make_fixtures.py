"""Write small real checkpoints. Needs torch 2.15, the last version that can write TorchScript. Author: Sandeep Belgavi."""
import sys
import warnings
from pathlib import Path

import torch

warnings.simplefilter('ignore')


class Scale(torch.nn.Module):
    def __init__(self):
        super().__init__()
        self.w = torch.nn.Parameter(torch.tensor([1.0, 2.0]))

    def forward(self, x):
        return x * self.w


out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
m = Scale()
torch.save(m.state_dict(), out / 'zip_state.pt')
torch.save(m.state_dict(), out / 'legacy_state.pt', _use_new_zipfile_serialization=False)
torch.save({'model': m.state_dict(), 'step': 12}, out / 'legacy_training.ckpt', _use_new_zipfile_serialization=False)
torch.jit.save(torch.jit.script(m), str(out / 'scripted.pt'))
torch.export.save(torch.export.export(m, (torch.ones(2),)), str(out / 'exported.pt2'))
print('wrote', len(list(out.iterdir())), 'files with torch', torch.__version__)
