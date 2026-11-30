# Chaining on a Stored Response Ignores Your Edited History: previous_response_id and a History Digest

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Chaining on a Stored Response Ignores Your Edited History: previous_response_id and a History Digest* (https://aicassindra.com/blogs/agents/response_chaining_local_history_edits.html).

`chain.py` runs a four-request help desk conversation against an in-memory provider that stores the context behind each response id (the shape of `previous_response_id`), with a redaction and a compaction in between, under three policies: always chain, chain only when a digest of the local history matches the digest recorded with the response, and never chain.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install for `example.py` and the tests.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: always chaining leaves the redacted card digits in front of the model on 2 of 2 later requests and ignores the compaction; the digest policy and never chaining leak on none. Messages uploaded per request: 1, 1, 1, 1 (always), 1, 1, 5, 4 (digest), 1, 3, 5, 4 (never).

## Limitations

No provider is called and no tokens are counted. The digest rule follows pydantic-ai PR 12575; this is not pydantic-ai code. All data is synthetic. Views are my own and do not represent any employer, past or present.
