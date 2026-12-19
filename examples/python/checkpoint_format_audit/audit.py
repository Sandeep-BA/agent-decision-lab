"""Classify model checkpoint files without unpickling them. Author: Sandeep Belgavi.

Reads file headers and ZIP member names only. Nothing is deserialized, so it is safe to point at untrusted files.
"""
import argparse
import json
import os
import zipfile
from pathlib import Path

# torch.save's legacy format starts with the pickled integer 0x1950a86a20f9469cfc6c.
LEGACY_MAGIC = b'\x8a\x0a' + (0x1950a86a20f9469cfc6c).to_bytes(10, 'little')
VERDICTS = {
    'torch_zip': ('loads', 'no change'),
    'torch_legacy': ('refused', 'load once with weights_only=False if trusted, then torch.save again'),
    'torchscript': ('refused', 'needs the model code: export with torch.export, or extract weights on PyTorch 2.15'),
    'torch_export': ('not a torch.load file', 'load with torch.export.load'),
    'old_tar': ('refused', 'load once with weights_only=False if trusted, then torch.save again'),
    'safetensors': ('not a torch.load file', 'load with safetensors'),
    'gguf': ('not a torch.load file', 'load with a GGUF runtime'),
    'other_zip': ('unknown', 'inspect by hand'),
    'unknown': ('unknown', 'inspect by hand'),
}


def classify(path):
    with open(path, 'rb') as f:
        head = f.read(512)
    if head[:4] == b'PK\x03\x04':
        try:
            names = [n.split('/', 1)[-1] for n in zipfile.ZipFile(path).namelist()]
        except zipfile.BadZipFile:
            return 'unknown'
        if 'constants.pkl' in names:
            return 'torchscript'
        if any(n.startswith('models/') and n.endswith('.json') for n in names):
            return 'torch_export'
        return 'torch_zip' if 'data.pkl' in names else 'other_zip'
    if head[:1] == b'\x80' and head[2:14] == LEGACY_MAGIC:
        return 'torch_legacy'
    if head[:4] == b'GGUF':
        return 'gguf'
    if head[257:262] == b'ustar':
        return 'old_tar'
    size = os.path.getsize(path)
    if len(head) > 8 and head[8:9] == b'{' and 2 <= int.from_bytes(head[:8], 'little') <= size - 8:
        return 'safetensors'
    return 'unknown'


def scan(root, suffixes=('.pt', '.pth', '.bin', '.ckpt', '.pt2', '.safetensors', '.gguf')):
    for p in sorted(Path(root).rglob('*')):
        if p.is_file() and p.suffix.lower() in suffixes:
            kind = classify(p)
            yield {'path': p.relative_to(root).as_posix(), 'bytes': p.stat().st_size, 'format': kind,
                   'torch_2_16_default': VERDICTS[kind][0], 'action': VERDICTS[kind][1]}


def main():
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument('root')
    a.add_argument('--json', action='store_true')
    args = a.parse_args()
    rows = list(scan(args.root))
    if args.json:
        print(json.dumps(rows, indent=1))
    else:
        for r in rows:
            print(f"{r['path']:26}{r['format']:15}{r['torch_2_16_default']:24}{r['action']}")
    raise SystemExit(1 if any(r['torch_2_16_default'] == 'refused' for r in rows) else 0)


if __name__ == '__main__':
    main()
