# Model Confidence Is Not an Approval Policy: Route Agent Actions to People by Effect

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Model Confidence Is Not an Approval Policy: Route Agent Actions to People by Effect* (https://aicassindra.com/blogs/system_design/agent_approval_routing_effect_not_confidence.html).

`example.py` generates 600 synthetic refund proposals with a fixed seed, deliberately overconfident, checks calibration on the first 300 with Wilson lower bounds, and compares four approval routing policies on the other 300: the existing effect rules, a confidence gate, effect rules where confidence only adds review, and calibrated relief.

## Prerequisites

CPython 3.11 or newer (recorded with 3.13.5 on Windows 11). Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json` holds the calibration table and the four policy results.

## Limitations

The data is generated, not measured from any model; it illustrates the method. Calibration must be redone for each model, prompt and case mix. All data is synthetic. Views are my own and do not represent any employer, past or present.
