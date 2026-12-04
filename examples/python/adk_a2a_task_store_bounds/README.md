# ADK Python 2.16 Bounds A2A Task Retention and Caller Access

Author: **Sandeep Belgavi**.

Companion article (planned): https://aicassindra.com/blogs/a2a/adk_python_2_16_a2a_task_store_bounds.html

Test the December 3 default-store change and design safe client recovery for expiry, eviction and caller-scoped lookups.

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

Version-specific private API probe; do not import the private class in application integration code.

Views are my own and do not represent any employer, past or present.
