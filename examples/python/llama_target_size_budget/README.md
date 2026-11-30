# llama.cpp 1.1 Quantizes to a File-Size Budget: How --target-size Picks Per-Tensor Types

Author: **Sandeep Belgavi**.

Original teaching example for https://aicassindra.com/blogs/gpu/llama_cpp_1_1_target_size_quantization.html.

`budget.py` does the bits-per-weight arithmetic behind llama.cpp's `--target-size`: bits per weight from ggml block layouts, the weight count of a model shape, KV cache size, the weight budget left in a VRAM budget and a two-type mix that hits a target. `budget.py mix FILE.gguf` reads a real GGUF tensor table and reports the type shares and average bits per weight.

## Prerequisites

CPython 3.11 or newer (recorded with 3.13.5 on Windows 11). Standard library only. No quantization is run.

## Commands

From this directory:

```text
python budget.py
python budget.py mix model.gguf
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: 7,615,283,200 weights for the Qwen2.5-7B shape, 1.75 GiB of F16 KV cache at 32,768 tokens, a 5.25 GiB weight budget on an 8 GiB GPU with 1 GiB overhead, a target of 5.92 bits per weight and about 40 percent of weights at Q6_K in a Q5_K/Q6_K split. `measured-qwen2.5-1.5b-ollama.json` shows a Q4_K_M file averaging 5.08 bits per weight.

## Limitations

Calculation, not measurement, except the `mix` reading of a real file. The overhead figure is an assumption; measure your runtime. llama.cpp's own allocation uses measured per-tensor error and will not split by count. All data is synthetic. Views are my own and do not represent any employer, past or present.
