# fma_contraction_drift

**Author: Sandeep Belgavi**

Companion to the guide *AMD MOAT Ports: HIP Fuses Multiply-Adds Across Statements and Exact Tests Break* on
aicassindra.com (https://aicassindra.com/blogs/gpu/amd_moat_hip_fp_contract_fma_drift.html).

AMD's December 11, 2026 MOAT porting report notes that `-ffp-contract=fast` is clang's default for HIP and fuses
multiply-adds across expressions, where nvcc fuses only within one, and that tests with exact floating-point
expectations notice. This example shows the arithmetic effect on the CPU. Python 3.13's `math.fma` rounds once, like
the hardware fused multiply-add, so the same computation can be done both ways on any machine.

- `fma_probe.py` computes `a*b - a*b`, `x*x - x*x` for 10,000 random x, and 2,000 random 64-element dot products,
  each with separate rounding and with one fused multiply-add per step.
- `tolerances.py` holds the helpers from the guide: a tolerance derived from the number of rounded operations and
  the sum of absolute terms, and `sqrt(x*x - y*y)` rewritten so rounding cannot make it NaN.

**No GPU code, compiler or HIP runtime is used.** The probe shows what contraction does to arithmetic, not what any
particular compiler emits for your kernel.

Files: fma_probe.py, tolerances.py, test_fma_probe.py, recorded_output.txt, expected_output.json, requirements.txt,
.env.example.

## Prerequisites

Python 3.13 or newer (for `math.fma`), standard library only. Recorded with Python 3.13.5 on Windows 11 (x86-64).
No credentials are used; `.env.example` is empty on purpose.

## Run

```
python fma_probe.py
python fma_probe.py --json out.json
python -m unittest -v
```

## Expected results

```
a*b - a*b, a=1/3, b=3:  separate 0.0  contracted -5.551115123125783e-17
sqrt(x*x - x*x): 5030 of 10000 contracted results are negative (NaN after sqrt); e.g. x=1.7899567764583166 gives -1.3787467506079505e-16
64-element dot products: 1486 of 2000 differ bitwise; max relative difference 1.305e-13
derived tolerance close(plain, fused, 64, scale) accepts 2000 of 2000
safe_hypot_diff(x, x): 0 NaN and 0 nonzero results of 10000
```

The random inputs use fixed seeds, so the counts are exactly reproducible with IEEE 754 double arithmetic.

## Tests

Five tests, all passing on Python 3.13.5: the same-product case, a one-line demonstration that `fma` rounds once,
equality with `expected_output.json`, the derived tolerance accepting every dot product, and the helpers.

## Limitations

- CPU arithmetic only. GPU compilers may also reassociate, use different reduction orders or flush denormals; those
  effects are not shown.
- The derived tolerance is a practical bound for these sums, not a proof for every algorithm. Derive one for your own
  computation.
- Fusing once per step is one contraction pattern. A compiler may fuse different operations in your code.
