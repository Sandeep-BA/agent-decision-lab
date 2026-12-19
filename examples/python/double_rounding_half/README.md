# double_rounding_half

**Author: Sandeep Belgavi**

Companion to the guide *PyTorch 2.16 Rounds float64 to Half Precision Once, Not Twice* on aicassindra.com
(https://aicassindra.com/blogs/quantization/pytorch_2_16_float64_half_double_rounding.html).

`double_rounding.py` rounds float64 values to float16 and bfloat16 on exact fractions in three ways: once, through float32 with two nearest roundings, and through float32 with round to odd first. It also counts how often uniform samples differ.

Files: double_rounding.py, test_double_rounding.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer, standard library only; recorded with Python 3.13 on Windows 11. torch 2.16.0 (CPU) is optional; one test uses it and is skipped without it.

## Run

```
python double_rounding.py
python -m unittest -v
python -m pip install torch==2.16.0 --index-url https://download.pytorch.org/whl/cpu
python -m unittest -v
```

## Expected output

```
input                                 target                    once     through float32        round to odd
just above a float16 midpoint         float16           1.0009765625                 1.0        1.0009765625
just below the next midpoint          float16           1.0009765625         1.001953125        1.0009765625
exactly on the midpoint               float16                    1.0                 1.0                 1.0
just above a bfloat16 midpoint        bfloat16             1.0078125                 1.0           1.0078125
integer 2**24 + 2**16 + 1             bfloat16            16908288.0          16777216.0          16908288.0
just below the float16 overflow edge  float16                65504.0                 inf             65504.0
0.1                                   float16        0.0999755859375     0.0999755859375     0.0999755859375
float16: 18 of 400000 uniform samples differ; estimate 2**-14 gives 24.4
bfloat16: 3 of 400000 uniform samples differ; estimate 2**-17 gives 3.1
```

## Tests

Five tests: the direct path matches `struct` on hard inputs, half of the float16 midpoint neighbours are wrong through float32, the worked cases, the rate against the estimate, and PyTorch 2.16 against the exact result. The last one is skipped without torch. With torch the suite takes about a minute.

## Limitations

- Only finite float64 inputs are covered.
- The PyTorch comparison ran on the CPU wheel; no GPU kernel was measured.
- The uniform sample is a check on arithmetic, not a model of real weights.
