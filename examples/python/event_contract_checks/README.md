# event_contract_checks

**Author: Sandeep Belgavi**

Companion to the guide *Schema-Compatible Event Changes Can Still Change Agent Decisions: Data Contracts With Semantic Checks* on aicassindra.com
(https://aicassindra.com/blogs/system_design/agent_event_data_contracts_semantic_checks.html).

A ReturnApproved event changes in seven ways. `compatible()` applies simplified Avro schema-resolution rules for BACKWARD, FORWARD and FULL modes; `semantic_problems()` checks a sample event against a data contract (unit and range of amount, agreed reason codes, required context fields). The unit change passes every registry mode and is caught only by the contract check.

Files: `contract.py` (schema v1, contract, change generator, both checks), `test_contract.py`, `expected_output.json` (output of `python contract.py`).

## Prerequisites

Python 3.11 or newer; tested with Python 3.13 on Windows. Standard library only for the tests. No model provider is called and no credentials are needed.

## Run

```
python contract.py
python -m unittest -v
```

## Expected results

| Change | BACKWARD | FORWARD | FULL | Contract check |
| --- | --- | --- | --- | --- |
| add field with default | accept | accept | accept | pass |
| add field without default | reject | accept | reject | pass |
| remove field with default | accept | accept | accept | pass |
| remove reason_code (no default) | accept | reject | reject | fail |
| rename amount, no alias | reject | reject | reject | fail |
| amount in paise instead of rupees | accept | accept | accept | fail |
| add enum symbol | accept | reject | reject | fail |

## Tests

The tests check the full verdict matrix, that NONE accepts everything, that the unit change passes every mode but fails the contract, and that an enum default makes an old reader tolerant of a new symbol.

## Limitations

- Schema resolution is simplified: no aliases, unions, type promotion or transitive history. Use your registry's own compatibility API in CI.
- The contract is a manually maintained dictionary; tools such as a schema registry's rule sets or a contract-testing framework can hold the same assertions.
- Consumers are not executed here; the companion lab models what each consumer does at run time.
