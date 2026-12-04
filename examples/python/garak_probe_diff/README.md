# Garak 0.18 Changes Default Probes and Your Evaluation Baseline

Author: **Sandeep Belgavi**.

Companion article (planned): https://aicassindra.com/blogs/llm_security/garak_0_18_default_probe_shift.html

Audit the December 4 default-probe change with versioned selections, stable denominators and explicit skipped outcomes.

## Prerequisites and commands

Python 3.13. Use a fresh virtual environment, then:

```text
python -m pip install -r requirements.txt
python demo.py
python -m unittest discover -v
```

The `.env.example` file is a template and is not loaded automatically. No credentials are required.

## Fixtures and expected output

Synthetic inputs are explicit in demo.py. The program asserts the documented outcomes before returning JSON with `tested: true`; an assertion failure exits nonzero. Read the assertions for exact boundary cases. `recorded-output.json`, when present, is evidence from a local execution, not a promised production result.

## Limitations

Versioned metadata comparison only; no probes executed and no model safety claims.

Views are my own and do not represent any employer, past or present.
