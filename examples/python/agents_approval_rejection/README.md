# OpenAI Agents 0.26.1 Keeps Rejected Calls Rejected During Approval

Author: **Sandeep Belgavi**.

Original teaching example, companion to *OpenAI Agents 0.26.1 Keeps Rejected Calls Rejected During Approval* (https://aicassindra.com/blogs/agents/openai_agents_python_0_26_1_approval_decisions.html).

`example.py` uses a scripted local model (no provider call) that asks for two calls to an approval-gated `issue_store_credit` tool. The operator rejects one and approves the other with `always_approve=True`, in both orders, and the script reports which credits ran. Recordings for openai-agents 0.26.0 and 0.26.1 are included.

## Prerequisites

CPython 3.10 or newer and `pip install -r requirements.txt` for the live test. No API key is needed.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

On 0.26.0, rejecting CASE-7101 and then always-approving CASE-7102 ran both credits. On 0.26.1 only CASE-7102 runs in either order, and a later CASE-7103 call still runs without a new prompt.

## Limitations

One tool and a scripted model. Nested-agent approval keys (also fixed in 0.26.1) are described in the article, not exercised here. All data is synthetic. Views are my own and do not represent any employer, past or present.

## Configuration

The accompanying `.env.example` documents optional settings. Offline tests need no secrets.
