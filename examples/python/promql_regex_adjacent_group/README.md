# Prometheus 3.13.6 Fixes Regex Matches That Can Distort Alerts

Author: **Sandeep Belgavi**.

Companion article (planned): https://aicassindra.com/blogs/observability/prometheus_3_13_6_regex_matcher_fix.html

Use synthetic rule tests to check exact series membership across the December 3 release and its predecessor.

## Prerequisites and commands

Python 3.13. Use a fresh virtual environment, then:

```text
python -m pip install -r requirements.txt
python demo.py
python -m unittest discover -v
```

The `.env.example` file is a template and is not loaded automatically. Supply the two pinned official promtool binaries through the listed environment variables.

## Fixtures and expected output

Synthetic inputs are explicit in demo.py and fixture.yml. The program asserts the documented outcomes before returning JSON with `tested: true`; an assertion failure exits nonzero. Read the assertions for exact boundary cases. `recorded-output.json`, when present, is evidence from a local execution, not a promised production result.

## Limitations

Exact synthetic selectors only; no production queries or complete release validation.

Views are my own and do not represent any employer, past or present.
