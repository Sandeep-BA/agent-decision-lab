# A Right Answer Reached by the Wrong Route: Record Which Rule and Record an Agent Used, Then Check Them Outside the Agent

Author: **Sandeep Belgavi**.

Original teaching example, companion to *A Right Answer Reached by the Wrong Route: Record Which Rule and Record an Agent Used, Then Check Them Outside the Agent* (https://aicassindra.com/blogs/agents/agent_route_check_decision_provenance.html).

`route.py` records provenance (order, policy version, rule) with each refund decision and runs two checks: an end-state check that compares only the amount, and a route check, written independently of the agent, that derives the expected order, version and rule from the CASE, the order store and the policy table.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: all six synthetic decisions pass the amount check; the route check rejects three: CASE-5103 cites policy version 2 instead of 3, CASE-5104 read the sibling order ORD-7005 that belongs to CASE-5105, and CASE-5106 recorded no provenance at all.

## Limitations

Orders, policies and decisions are synthetic and chosen so that every amount matches. A real decision may depend on several records and rules, each needing an identifier and an expected source. All data is synthetic. Views are my own and do not represent any employer, past or present.
