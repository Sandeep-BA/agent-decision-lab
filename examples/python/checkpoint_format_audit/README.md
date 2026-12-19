# checkpoint_format_audit

**Author: Sandeep Belgavi**

Companion to the guide *PyTorch 2.16 Stops Loading Two Old Checkpoint Formats: Find Yours First* on aicassindra.com
(https://aicassindra.com/blogs/llm_security/pytorch_2_16_torch_load_legacy_checkpoints.html).

`audit.py` classifies checkpoint files from their headers and ZIP member names, without unpickling anything, and exits 1 when PyTorch 2.16 would refuse one. `make_fixtures.py` writes five real files with PyTorch 2.15 and `load_probe.py` shows what `torch.load` does with each.

Files: audit.py, make_fixtures.py, load_probe.py, test_audit.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer. The audit and its tests use the standard library only. The fixtures need torch 2.15.0 and the probe was recorded with torch 2.15.0 and 2.16.0 CPU wheels.

## Run

```
python audit.py path/to/checkpoints
python -m unittest -v
python -m pip install torch==2.15.0 --index-url https://download.pytorch.org/whl/cpu
python make_fixtures.py fixtures
python audit.py fixtures
python load_probe.py fixtures
```

## Expected output

```
wrote 5 files with torch 2.15.0+cpu
$ python audit.py fixtures
exported.pt2              torch_export   not a torch.load file   load with torch.export.load
legacy_state.pt           torch_legacy   refused                 load once with weights_only=False if trusted, then torch.save again
legacy_training.ckpt      torch_legacy   refused                 load once with weights_only=False if trusted, then torch.save again
scripted.pt               torchscript    refused                 needs the model code: export with torch.export, or extract weights on PyTorch 2.15
zip_state.pt              torch_zip      loads                   no change
exit 1
$ python load_probe.py fixtures   # torch 2.15
torch 2.15.0+cpu
exported.pt2            RuntimeError                RuntimeError
legacy_state.pt         loads OrderedDict           loads OrderedDict
legacy_training.ckpt    loads dict                  loads dict
scripted.pt             RuntimeError                loads RecursiveScriptModule
zip_state.pt            loads OrderedDict           loads OrderedDict
$ python load_probe.py fixtures   # torch 2.16
torch 2.16.0+cpu
exported.pt2            RuntimeError                RuntimeError
legacy_state.pt         UnpicklingError             loads OrderedDict
legacy_training.ckpt    UnpicklingError             loads dict
scripted.pt             RuntimeError                RuntimeError
zip_state.pt            loads OrderedDict           loads OrderedDict
```

## Tests

Two tests on synthetic headers: nine files are classified, and a pickle that would run code when loaded is classified without being loaded.

## Limitations

- Classification reads headers and names; it does not prove that a file is intact or safe.
- Files with unusual suffixes are skipped.
- The old tar branch is recognised by its header and was not tested with a real file.
- Run `load_probe.py` only on files you created.
