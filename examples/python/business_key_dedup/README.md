# A Re-Planning Agent Opens the Same Return Twice: Deduplicate on a Business Key, Not a Request ID

Author: **Sandeep Belgavi**.

Original teaching example, companion to *A Re-Planning Agent Opens the Same Return Twice: Deduplicate on a Business Key, Not a Request ID* (https://aicassindra.com/blogs/system_design/agent_replan_duplicate_business_key.html).

`returns.py` creates returns with two layers of deduplication: a request-id table for retries of the same call, and a partial unique index on (order, normalised ISBN-13) over open returns for different requests about the same item. `create_return` reports `created`, `replayed` or `existing`. `isbn13` strips separators and checks the check digit. `example.py` replays a retry, a re-planned run, a help-desk entry with a hyphenated ISBN and a later legitimate return, with and without the business key, and races six agents.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: with request ids only, three returns are open for one damaged book; with the business key, one, and a new return is allowed after the first is refunded; without ISBN normalisation the hyphenated entry duplicates; six concurrent agents create exactly one return.

## Limitations

SQLite partial indexes; PostgreSQL supports the same index and INSERT ... ON CONFLICT with an index predicate. All data is synthetic. Views are my own and do not represent any employer, past or present.
