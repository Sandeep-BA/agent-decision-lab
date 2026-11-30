# Most GPU Kernel Library Bugs in One Study Began Outside the Kernel: Validate the Whole Stack Before Serving

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Most GPU Kernel Library Bugs in One Study Began Outside the Kernel: Validate the Whole Stack Before Serving* (https://aicassindra.com/blogs/gpu/gpu_kernel_library_stack_validation.html).

`checks.py` has two release checks for a serving image: `check_stack()` compares installed and build-time versions (GPU capability, driver, CUDA runtime, framework build, kernel library build) with declared requirements, and `run_contract()` compares kernels with a float64 reference using dtype-aware tolerances on aligned and boundary lengths. The kernels are pure-Python stand-ins with emulated half precision.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install. No GPU is used.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: the five synthetic stacks yield no problem, a framework built against CUDA 11.3 on a CUDA 11.6 host, a compute capability 7.0 GPU, a runtime newer than the driver, and a library built for the previous framework release; the tiled kernel that drops its last partial tile passes every aligned length and fails at lengths 1, 63, 65, 1000 and 4097; fp16 accumulation passes lengths up to 512 and fails 11 of 20 cases at 4096.

## Limitations

Version rules and numbers are synthetic; check your library's published requirements. Emulated binary16 arithmetic shows the effect of accumulation precision, not the behaviour of any real kernel. All data is synthetic. Views are my own and do not represent any employer, past or present.
