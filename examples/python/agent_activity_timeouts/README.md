# Agent Activity Timeouts Must Include Queue Waits and Retries

Author: **Sandeep Belgavi**.

Companion article (planned): https://aicassindra.com/blogs/system_design/agent_activity_schedule_timeouts.html

Separate queue wait, attempt duration and total retry time with a deterministic timeline and explicit failure outcomes.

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

Integer virtual time; fixed backoff; no Temporal worker, heartbeat transport or remote cancellation.

Views are my own and do not represent any employer, past or present.
