# An Approval Can Arrive Before the Workflow Waits for It: Record Human Decisions in a Durable Inbox

Author: **Sandeep Belgavi**.

Original teaching example, companion to *An Approval Can Arrive Before the Workflow Waits for It: Record Human Decisions in a Durable Inbox* (https://aicassindra.com/blogs/system_design/agent_approval_arrives_before_wait.html).

`model.py` is the rule model behind the interactive lab: five ways to receive an approval decision (drop if not waiting, process memory, durable inbox keyed by request, durable inbox keyed by request and draft version, callback token issued at the wait), replayed over timelines of previews, revisions, waits, decisions and worker restarts, with a deadline and an optional resubmission. The site's JavaScript port is checked against it preset by preset. `example.py` prints every preset's metrics.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: early click lost under drop and applied at minute 6 by memory and both inboxes; lost by memory across a restart; a version 1 approval applied to version 2 by the request-keyed inbox and by memory; the versioned inbox proceeds at minute 30 on a fresh approval; the token policy refuses the early click and applies the resubmission at minute 20; first decision wins on a double click; a decision after the deadline is recorded only.

## Limitations

A rule model: one workflow per request, instant delivery, no engine retries. Temporal and Step Functions behaviour is summarised from their documentation, not run. All data is synthetic. Views are my own and do not represent any employer, past or present.
