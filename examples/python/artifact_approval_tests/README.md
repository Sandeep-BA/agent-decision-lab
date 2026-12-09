# artifact_approval_tests

**Author: Sandeep Belgavi**

Companion to the guide *Approval Tests for Agent-Produced Artifacts: Scrub, Diff the Decision, Review the Change* on
aicassindra.com (https://aicassindra.com/blogs/system_design/agent_artifact_approval_tests.html).

Five synthetic Belgavi's Book Store cases, CASE-6301 to CASE-6305 (Jenya, Tanishka, Geetha, Dinky, Hansini), each with a
recorded model decision. A pure renderer produces a customer email and a case record for every case. The approval
comparison scrubs timestamps and message ids, replaces the free-text agent note by field name, and reports decision
changes (`case_id`, `action`, `amount`, `reason_code`) separately from presentation changes.

Files: `approval.py` (fixtures, two recordings, two templates, renderer, scrubbers, `compare`, file-based `verify`),
`test_approval.py`, `expected_output.json` (output of `python approval.py`).

## Prerequisites

Python 3.11 or newer, standard library only. Tested with Python 3.13. No model is called; decisions are replayed from
the recordings in `approval.py`.

## Run

```
python approval.py
python -m unittest -v
python approval.py --write-approved ./approved   # optional: write approved files to review
```

| Run | Unchanged | Presentation | Decision |
| --- | --- | --- | --- |
| Same inputs twice, no scrubbers | 0 | 5 | 0 |
| Same inputs twice, with scrubbers | 5 | 0 | 0 |
| New email template, same decisions | 0 | 5 | 0 |
| New recording (CASE-6304 refund to replacement, three notes reworded) | 4 | 0 | 1 |

`verify` writes `<case>.received.txt` next to `<case>.approved.txt` on a mismatch and never approves by itself; the test
simulates the human review step by renaming the received files.

## Limitations

- Two artifact types and five cases; real suites need one approved file per case and artifact type.
- The scrubbers match this renderer's timestamp and id formats only. Scrub by field name for anything in the decision
  fields, never by value shape.
- Recordings are fixed stand-ins for replayed model outputs; they say nothing about model quality.
