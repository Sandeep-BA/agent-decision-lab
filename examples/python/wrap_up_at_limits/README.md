# Pydantic AI 2.78 Reserves Time for an Incomplete Final Answer

Author: **Sandeep Belgavi**.

Companion article (planned): https://aicassindra.com/blogs/agents/pydantic_ai_2_78_wrap_up_at_limits.html

Understand the December 2 release change, projected limits, structured output and the distinction between partial and complete results.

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

Offline FunctionModel and local sleeps. Call count is timing dependent. No provider billing or inference measured.

Views are my own and do not represent any employer, past or present.
