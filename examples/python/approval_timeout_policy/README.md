# Give Unanswered Agent Approvals Explicit Deadlines and Safe Timeout Outcomes

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Give Unanswered Agent Approvals Explicit Deadlines and Safe Timeout Outcomes* (https://aicassindra.com/blogs/system_design/agent_approval_timeout_outcomes.html).

`example.py` keeps agent-proposed actions for a returns desk in an approvals table with a state, a deadline and a version. A person's answer and a timer sweep are each a single conditional `UPDATE`: an answer counts only while the request is open, strictly before the deadline, for the version the approver saw, and from an approver allowed at that stage. When a deadline passes, the policy for the risk class decides: low risk is applied and queued for review, medium escalates to a second approver for 60 minutes and is then denied, high expires. Action intents go into an outbox in the same transaction. SQLite stands in for your database, and a simulated minute clock stands in for the trusted database clock.

## Prerequisites

CPython 3.11 or newer (recorded with 3.13.5). Standard library only (`sqlite3`); nothing to install.

## Commands

From this directory:

```text
python example.py           # replay both scenarios in fixtures.json
python example.py --write   # refresh expected.json
python -m unittest -v test_example.py
```

## Expected output

The `morning` scenario reproduces the article's eight requests: four approved by a person (CASE-5104 by the second approver after escalation, CASE-5108 by the first approver after escalation), one applied under the review rule, two denied and one expired, with a 13:10 approval for CASE-5106 recorded and ignored. The `delayed_sweeper` scenario runs the same answers with a single sweep at 13:20: late answers do not win, and medium requests whose escalation stage already expired are denied in the same sweep rather than given fresh time.

## Limitations

SQLite's `BEGIN IMMEDIATE` stands in for a row lock; in PostgreSQL use `SELECT ... FOR UPDATE` and `now()` from the database. The clock is simulated, deadlines are wall-clock minutes (no business calendar), and the outbox is not dispatched. The risk class comes from the fixture, not from a model. All data is synthetic. Views are my own and do not represent any employer, past or present.

## Configuration

`.env.example` documents that the offline example needs no settings or secrets.
