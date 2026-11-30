# Checker run on locally installed Ollama model files

Author: Sandeep Belgavi. Recorded 2026-11-30 on Windows 11 with CPython 3.13.5: `python gguf_check.py <blob>`.
Each blob is a GGUF file in the local Ollama store (`~/.ollama/models/blobs`). No model was run.

| Ollama model | File size (bytes) | Tensors | Bytes after the last tensor | Findings |
| --- | --- | --- | --- | --- |
| all-minilm:latest | 45949216 | 101 | 0 | 0 |
| qwen2.5:0.5b-instruct | 397807936 | 290 | 0 | 0 |
| qwen2.5:1.5b | 986048512 | 338 | 0 | 0 |
| llama3.2:latest | 2019377376 | 255 | 0 | 0 |

Files written by gguf-py 0.19.0 `GGUFWriter` end with padding to the alignment (26 bytes in a
three-tensor test file), so the checker allows up to `general.alignment - 1` bytes.
