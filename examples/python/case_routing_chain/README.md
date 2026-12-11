# case_routing_chain

**Author: Sandeep Belgavi**

Companion to the guide *Put the Agent at the End of a Chain of Responsibility, Not the Front* on aicassindra.com
(https://aicassindra.com/blogs/system_design/agent_case_routing_chain_of_responsibility.html).

A chain of deterministic handlers routes help-desk cases for Belgavi's Book Store. `chain.py` compares four layouts on the same nine synthetic cases: rules only, an agent first, an agent late in shadow mode and an agent late in live mode, with a stand-in agent function instead of a model.

Files: chain.py, test_chain.py, expected_output.json.

## Prerequisites

Python 3.11 or newer; tested with Python 3.13 on Windows. Standard library only. No model provider is called.

## Run

```
python chain.py
python -m unittest -v
```

## Expected results

Rules only sends 5 of 9 cases to people. Agent first makes 9 agent calls, sends 2 cases to people and answers the duplicate case CASE-5109 with ask_for_receipt. Agent late in shadow mode makes 5 calls and logs 3 proposals (CASE-5103 receipt, CASE-5105 photo, CASE-5106 address) without acting. Agent late in live mode makes 5 calls and sends 2 cases to people; its approve_refund for CASE-5108 is outside its contract and goes to a person.

## Tests

The tests check the recorded output, that the agent-first layout answers the duplicate, that the late agent leaves duplicates to rules, that an out-of-contract proposal passes to people, that shadow mode never handles a case, that a spent budget passes the case on, and that a chain without a terminal handler raises.

## Limitations

- The agent is a deterministic stand-in, so the example shows routing structure, not model quality.
- Nine cases are enough to show the shape, not to estimate rates.
