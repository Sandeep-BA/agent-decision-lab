# Give an Agent a Claim Check, Not the Document: Scoped References, Content Hashes and Retention

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Give an Agent a Claim Check, Not the Document: Scoped References, Content Hashes and Retention* (https://aicassindra.com/blogs/system_design/agent_claim_check_scoped_references.html).

`example.py` holds a content-addressed claim store with opaque references, a resolve tool that checks the requesting principal (the case), the SHA-256 content hash, retention and a per-step size limit, and an audit list. `scenario()` replays one help-desk return case: the owner reads the invoice, a reference from another case, an invented reference and a replaced blob are refused, and a replay after 30-day retention fails while retention sized from the dispute window succeeds.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: a 280-byte message for a 180,045-byte attachment; owner read ok; `not_authorized_for_case`, `unknown_reference`, `hash_mismatch` and `retention_ended` for the four failure cases; sized retention ok.

## Limitations

An in-memory store and a day counter. Real object stores add their own consistency, lifecycle and access-policy rules. All data is synthetic. Views are my own and do not represent any employer, past or present.
