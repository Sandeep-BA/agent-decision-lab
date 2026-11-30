# A Tool That Asks for Confirmation Must Pause the Workflow, Not Hand an Error to the Next Node

Author: **Sandeep Belgavi**.

Original teaching example, companion to *A Tool That Asks for Confirmation Must Pause the Workflow, Not Hand an Error to the Next Node* (https://aicassindra.com/blogs/agents/workflow_tool_confirmation_pause.html).

`workflow.py` is a three-node refund workflow (fetch the CASE, refund, notify) with a refund tool that needs human confirmation, run in two modes that mirror google/adk-java commit f98506455b (10 November 2026): `placeholder`, where the tool's "needs confirmation" error map becomes the node output, and `pause`, where the node raises an interrupt and a later answer reruns it. `parse_answer()` applies the strict answer rules. `example.py` runs nine scenarios.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: placeholder mode finishes with no refund and a customer message that says the refund is on its way; pause mode stops at `wf_tool_confirmation:wf@1/refund@1`, and approval refunds 1,250 once (the tool is called twice); an approval with `{"max_amount": 1000}` refunds 1,000; a rejection or an answer without `confirmed` issues nothing, while the unchecked notify node still promises a refund and the checked one says no refund was issued; `{"approved": true}` fails the node; a side effect placed before the confirmation request happens twice.

## Limitations

A teaching engine, not ADK: no persistence between processes, no expiry of pending approvals, no concurrent answers. No model is called. All data is synthetic. Views are my own and do not represent any employer, past or present.
