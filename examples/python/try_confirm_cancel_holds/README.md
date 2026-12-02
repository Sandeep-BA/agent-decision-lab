# Reserve, Then Confirm: Try-Confirm-Cancel for Agent Actions Across Services, Expiring Holds and the Cancel That Arrives First

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Reserve, Then Confirm: Try-Confirm-Cancel for Agent Actions Across Services, Expiring Holds and the Cancel That Arrives First* (https://aicassindra.com/blogs/system_design/agent_try_confirm_cancel_holds.html).

`tcc.py` is one Try-Confirm-Cancel participant with expiring holds. `example.py` runs five order scenarios at Belgavi's Book Store (a stock service holding copies, a payment service holding funds) against a naive participant and a robust one. The robust participant makes try, confirm and cancel idempotent per transaction id, writes a tombstone when a cancel arrives for a transaction it has never seen (so a late try is refused), and refuses to confirm a hold that has expired. There is no network, broker or database; the scripts replay the reorderings directly.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install. No credentials are needed.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`. Happy path and refused payment: both participants agree. Cancel before try: the naive stock service places a hold that nobody will confirm or cancel (1 copy held after the coordinator finished); the robust one refuses the late try. Retried try: naive holds 2 copies for a 1-copy order (1 left instead of 2). Confirm after expiry: naive confirms a lapsed hold after the copies were sold again and oversells by 1; robust refuses the confirm on both services, and the coordinator must tell the customer.

## Limitations

One logical clock, two participants, no persistence or crash recovery. The coordinator's own log, retries with backoff and the reply to the customer are left out. All data is synthetic. Views are my own and do not represent any employer, past or present.
