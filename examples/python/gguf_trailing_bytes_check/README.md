# Check a GGUF Before You Run It: Bytes After the Last Tensor and a Rewritten Chat Template

Author: **Sandeep Belgavi**.

Original teaching example for https://aicassindra.com/blogs/security/gguf_trailing_payload_chat_template_audit.html.

`gguf_check.py` reads a GGUF file's header, metadata and tensor table, computes where the tensor data must end, and reports bytes after it (more than `alignment - 1` is a finding) or a file shorter than its table, plus a SHA-256 of the embedded chat template and an optional comparison with a reference template. `make_fixture.py` writes small synthetic GGUF files for the tests.

## Prerequisites

CPython 3.11 or newer (recorded with 3.13.5 on Windows 11). Standard library only. `gguf==0.19.0` is optional and enables one extra test that compares the type table with gguf-py.

## Commands

From this directory:

```text
python -m unittest -v test_example.py
python gguf_check.py model.gguf
python gguf_check.py model.gguf --template-ref base_template.jinja
```

## Expected output

Clean files pass with 0 trailing bytes or less than the alignment, appended and truncated files are flagged, and template changes change the hash. `measured-ollama-files.md` records four real model files from a local Ollama store: 0 trailing bytes and no findings in each.

## Limitations

It does not read tensor data, so data hidden inside weights or other places inside the format is not detected. It never runs the chat template. It is a teaching implementation and was not compared with other scanners. All data is synthetic. Views are my own and do not represent any employer, past or present.
