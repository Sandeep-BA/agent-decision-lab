# Close Streamed Python Responses Before They Exhaust Connection Pools

Author: **Sandeep Belgavi**.

Companion article (planned): https://aicassindra.com/blogs/networking/python_requests_stream_pool_exhaustion.html

Reproduce response ownership in a local blocking pool and test cleanup on early returns and exceptions.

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

Local HTTP fixture only. The 0.2-second observation is not a performance benchmark.

Views are my own and do not represent any employer, past or present.
