# numpy_2_6_results

**Author: Sandeep Belgavi**

Companion to the guide *NumPy 2.6 Changes Some Results Without an Error* on aicassindra.com
(https://aicassindra.com/blogs/ai/numpy_2_6_results_change_without_error.html).

`probe.py` runs 23 small calls and ten Poisson samples and prints the results. Two recorded versions are included, so the differences can be read without installing NumPy.

All data is synthetic. No secrets are needed; `.env.example` holds no credentials.

Files: probe.py, measured_2.5.5.json, measured_2.6.0.json, test_measured.py, requirements.txt, .env.example.

## Prerequisites

Python 3.12 or newer (recorded with 3.13) and numpy 2.6.0. For a comparison, a second environment with numpy 2.5.5.

## Run

```
python -m unittest -v
pip install -r requirements.txt
python probe.py
```

## Expected output

The two recorded files: `status != "closed"` keeps two rows in 2.5.5 and three in 2.6.0 if one status is missing.

## Tests

Five tests read the recorded runs: missing text, large ids, silent results that became errors, time gaps, and Poisson samples.

## Limitations

- A selection from the release notes, not a complete list.
- Recorded on Windows x64; speed was not measured.
- Other 2.5 releases were not run.
