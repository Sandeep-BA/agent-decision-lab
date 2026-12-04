# Why One SQS FIFO Message Can Block Its Entire Group

Author: **Sandeep Belgavi**.

Companion article (planned): https://aicassindra.com/blogs/aws/sqs_fifo_message_group_blocking.html

Trace group ordering, visibility, batching and idempotent recovery without confusing queue throughput with group progress.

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

One message per receive; simplified virtual visibility; no AWS call or exact SQS emulator.

Views are my own and do not represent any employer, past or present.
