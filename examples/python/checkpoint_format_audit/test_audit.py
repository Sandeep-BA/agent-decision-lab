"""Author: Sandeep Belgavi. Synthetic headers only; torch is not needed."""
import io
import json
import pickle
import tempfile
import unittest
import zipfile
from pathlib import Path
import audit


def zipped(*names):
    b = io.BytesIO()
    with zipfile.ZipFile(b, 'w') as z:
        for n in names:
            z.writestr(n, b'x')
    return b.getvalue()


FILES = {
    'a_zip.pt': (zipped('a/data.pkl', 'a/version', 'a/data/0'), 'torch_zip'),
    'b_legacy.pth': (pickle.dumps(0x1950a86a20f9469cfc6c, protocol=2) + pickle.dumps(1001, protocol=2), 'torch_legacy'),
    'c_script.pt': (zipped('c/data.pkl', 'c/constants.pkl', 'c/code/x.py'), 'torchscript'),
    'd_export.pt2': (zipped('d/models/model.json', 'd/data/weights/w'), 'torch_export'),
    'e.safetensors': ((2).to_bytes(8, 'little') + b'{}', 'safetensors'),
    'f.gguf': (b'GGUF' + bytes(20), 'gguf'),
    'g_truncated.pt': (b'PK\x03\x04broken', 'unknown'),
    'h_plain_pickle.bin': (pickle.dumps({'w': [1, 2]}), 'unknown'),
    'i_docs.bin': (zipped('readme.txt'), 'other_zip'),
}


class AuditTest(unittest.TestCase):
    def test_classify(self):
        with tempfile.TemporaryDirectory() as d:
            for name, (data, want) in FILES.items():
                p = Path(d) / name
                p.write_bytes(data)
                self.assertEqual(audit.classify(p), want, name)
            rows = list(audit.scan(d))
        self.assertEqual(len(rows), len(FILES))
        self.assertEqual([r['path'] for r in rows if r['torch_2_16_default'] == 'refused'], ['b_legacy.pth', 'c_script.pt'])
        json.dumps(rows)

    def test_nothing_is_unpickled(self):
        class Trap:
            def __reduce__(self):
                return (exec, ("raise SystemExit('unpickled')",))
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'trap.pt'
            p.write_bytes(pickle.dumps(Trap()))
            self.assertEqual(audit.classify(p), 'unknown')


if __name__ == '__main__':
    unittest.main()
