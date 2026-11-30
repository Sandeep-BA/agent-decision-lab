# Grade Agent Runs by the End State They Leave, Not by One Reference Tool Sequence

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Grade Agent Runs by the End State They Leave, Not by One Reference Tool Sequence* (https://aicassindra.com/blogs/agents/agent_eval_end_state_grading.html).

`example.py` replays seven scripted runs of one refund task against a fake store and grades each with EXACT, IN_ORDER and ANY_ORDER tool-trajectory matching (my implementation of the semantics in the ADK evaluation documentation, not ADK code) and with an end-state grader: intended effects, forbidden effects and one ordering invariant recorded on the refund itself.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: EXACT fails the two valid alternative runs; IN_ORDER passes the double refund; ANY_ORDER passes the double refund and the refund issued before the return was confirmed; the end-state grader passes the three good runs and fails the four bad ones.

## Limitations

Scripted runs isolate grading behaviour; no model is called. With a real agent, run each case several times. All data is synthetic. Views are my own and do not represent any employer, past or present.
