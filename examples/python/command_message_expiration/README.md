# Queued Agent Commands With a Valid-Until

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Queued Agent Commands Need an Expiry: Message Expiration for Decisions That Go Stale* (https://aicassindra.com/blogs/system_design/agent_command_message_expiration.html).

`example.py` replays a synthetic three-hour dispatcher outage at a book store help desk. Six agent commands (a label message, a held copy, a refund, a pickup notice, a cancellation and a status message) are decided while the dispatcher is down and executed as it drains the queue. It compares three policies: no expiry, one broker TTL of two hours, and a per-command `valid_until` computed from a policy table and checked immediately before the effect, together with a case-version check.

## Prerequisites

CPython 3.11 or newer (recorded with 3.13). Standard library only; nothing to install. No broker, model or service is contacted.

## Commands

From this directory:

```text
python example.py                     # totals for the three policies
python example.py --rows broker_ttl   # one JSON line per command for one policy
python example.py --write             # refresh expected.json
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: with no expiry 6 commands run, 3 of them after their window closed (CASE-7101, 7102, 7105). One two-hour broker TTL runs 3, wrongly drops the refund that was valid for a day (CASE-7103) and still runs the cancellation whose window had closed (CASE-7105). The per-command valid-until runs 3 and skips the 3 expired commands.

## Limitations

Validity windows are illustrative; set real ones with the business owner. Time is simulated, so clock skew between producers and consumers is not modelled. The case-version check is shown as a function; it must be atomic with the side effect in a real adapter. All data is synthetic. Views are my own and do not represent any employer, past or present.

## Configuration

`.env.example` documents the settings; this example needs none.
