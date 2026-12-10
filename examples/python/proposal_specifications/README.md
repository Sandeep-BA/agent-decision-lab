# proposal_specifications

**Author: Sandeep Belgavi**

Companion to the guide *Check Agent Proposals Against Named Specifications That Say Which Clause Failed* on aicassindra.com
(https://aicassindra.com/blogs/system_design/agent_proposal_specification_objects.html).

An agent proposes refunds for Belgavi's Book Store cases; the refund service owns the policy as composable specifications. Each leaf has a name, a test, a reason and a SQL fragment, so one definition checks a proposal, explains every failing clause to the agent and the UI, and selects eligible rows in SQL.

Files: `specs.py` (leaves, `AllOf`/`AnyOf`, the `AUTO_REFUND` policy, four fixture proposals), `test_specs.py`, `expected_output.json` (output of `python specs.py`).

## Prerequisites

Python 3.11 or newer; tested with Python 3.13 on Windows. Standard library only for the tests. No model provider is called and no credentials are needed.

## Run

```
python specs.py
python -m unittest -v
```

## Expected results

| Case | Approved | Failing clauses |
| --- | --- | --- |
| CASE-8101 | yes | none |
| CASE-8102 | no | within return window; book unopened; arrived damaged |
| CASE-8103 | no | refund not above order total |
| CASE-8104 | no | fewer than 3 refunds this year; refund at most 2000 |

## Tests

The tests check the four decisions, that every failing clause is reported rather than only the first, the longer member window, and that the generated SQL selects exactly the proposals the in-memory check approves (SQLite, dates stored as ordinals).

## Limitations

- The SQL fragments are written for this schema; a real system needs parameterised queries and its own date arithmetic.
- No model is called; the proposals are fixtures. The point is what the deterministic layer decides and explains.
- Specifications are evaluated in full for complete explanations; for expensive checks you may want short-circuiting with a partial explanation.
