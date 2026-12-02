# One Durable Workflow per Case: Derive the Workflow ID From the Business Key and Choose the Conflict Policy

Author: **Sandeep Belgavi**.

Original teaching example, companion to *One Durable Workflow per Case: Derive the Workflow ID From the Business Key and Choose the Conflict Policy* (https://aicassindra.com/blogs/system_design/agent_workflow_id_per_case.html).

`model.py` replays ten synthetic triggers for five Belgavi's Book Store help-desk cases (CASE-5101 to CASE-5105) against a small model of the workflow-ID rules Temporal documents: at most one running execution per ID, the ID-conflict policy (FAIL, USE_EXISTING, TERMINATE_EXISTING), the ID-reuse policy for closed IDs (ALLOW_DUPLICATE, ALLOW_DUPLICATE_FAILED_ONLY, REJECT_DUPLICATE) and signal-with-start. It is not a Temporal server and calls no SDK.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install. No credentials are needed; `.env.example` lists the only optional setting, if any.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`, executions / extra refunds / lost triggers: a random ID per trigger 10 / 4 / none; the case ID with default policies 7 / 1 / T04 (three start errors); USE_EXISTING 7 / 1 / T04; TERMINATE_EXISTING 10 / 2 / none (three terminations); signal-with-start 7 / 1 / none (a completed case reopened under ALLOW_DUPLICATE); signal-with-start with ALLOW_DUPLICATE_FAILED_ONLY 6 / 0 / T08.

## Limitations

A rule model, not a server: no retention expiry, no history events, no worker scheduling. Check the policies against the SDK and server version you run. All data is synthetic. Views are my own and do not represent any employer, past or present.
