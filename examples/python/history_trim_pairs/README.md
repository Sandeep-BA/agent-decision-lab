# Trim Agent History Without Breaking Tool Calls and Results

Author: **Sandeep Belgavi**.

Companion article (planned): https://aicassindra.com/blogs/agents/agent_history_trim_tool_call_pairs.html

Compare message slicing, whole-turn selection and conservative repair using synthetic cost budgets and pair validation.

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

Declared costs and one-call turns; no provider tokenizer, serializer or model.

Views are my own and do not represent any employer, past or present.
