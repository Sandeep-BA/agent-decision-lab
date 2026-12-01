# Distinguish Agent Retries From Revised Commands With Intent Versions

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Distinguish Agent Retries From Revised Commands With Intent Versions* (https://aicassindra.com/blogs/system_design/agent_intent_version_retry_vs_revision.html).

`intents.py` runs one synthetic stream of refund commands from a re-planning agent (help-desk case CASE-4101 at Belgavi's Book Store) through three receivers: a key minted per request, a key equal to the intent id, and an intent id plus version plus payload fingerprint with supersession only before the effect. A separate `settle()` step applies pending refunds, like a payment job.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`. The per-request key pays 6 refunds for 2 intents (4 duplicates). The intent-id key pays 2 refunds but replays the first result for the revision, so order BB-1201 is refunded 30.00 instead of the revised 24.00. The versioned receiver pays 24.00 and 12.50 once each, refuses a version 2 resent with a different amount, refuses a revision after its version 1 was paid, and refuses a version 1 retry that arrives after version 2.

## Limitations

In-memory store; a real receiver needs the record, the version check and the effect in one transaction or behind a unique constraint. The fingerprint covers the payload only; decide per operation which fields belong in it. All data is synthetic. Views are my own and do not represent any employer, past or present.
