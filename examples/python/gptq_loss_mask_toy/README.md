# gptq_loss_mask_toy

**Author: Sandeep Belgavi**

Companion to the guide *llm-compressor 0.16 Builds the GPTQ Hessian From Masked Tokens: Calibrate on Responses, Keep BOS* on aicassindra.com
(https://aicassindra.com/blogs/quantization/llm_compressor_0_16_gptq_loss_mask_calibration.html).

`masked_hessian.py` is a numpy toy, not llm-compressor: one linear layer quantized to 3 bits with a textbook GPTQ loop, calibrated on all tokens, on response tokens only, or on response tokens plus a BOS-like outlier token. Synthetic prompt and response activations lie near different random subspaces. It reports the relative output error on held-out tokens of each kind, and round-to-nearest as a baseline.

Files: masked_hessian.py, test_masked_hessian.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer; recorded with Python 3.13 on Windows 11. numpy (pinned in requirements.txt; recorded with numpy 2.4.4). No GPU and no model download.

## Run

```
python -m pip install -r requirements.txt
python masked_hessian.py
python masked_hessian.py --seed 3
python -m unittest -v
```

## Expected output

```
numpy 2.4.4; 3-bit weights; seed 7; relative output error on held-out tokens (lower is better)
all_tokens         tokens=768  bos=0.01411 prompt=0.01415 response=0.01303
response_only      tokens=384  bos=0.05909 prompt=0.09479 response=0.00901
response_plus_bos  tokens=408  bos=0.01411 prompt=0.09723 response=0.00877
round_to_nearest   tokens=0    bos=0.05928 prompt=0.05892 response=0.05746
```

## Tests

Five tests over seeds 1 to 7: the response mask lowers response error, dropping BOS loses its compensation, prompt tokens pay for the mask, GPTQ beats round-to-nearest on calibrated kinds, and quantized weights lie on the 3-bit grid.

## Limitations

- A toy with synthetic activations: only the direction of the effects carries over, not the sizes.
- The accuracy numbers quoted in the guide are the pull-request authors' measurements on real models, not this toy.
- One layer, no activation quantization, no group-wise scales and no act-order.
