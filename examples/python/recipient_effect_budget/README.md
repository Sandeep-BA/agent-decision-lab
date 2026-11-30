# Cap What an Agent Can Do to One Customer: Per-Recipient Side-Effect Budgets in a Ledger the Agent Cannot Reset

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Cap What an Agent Can Do to One Customer: Per-Recipient Side-Effect Budgets in a Ledger the Agent Cannot Reset* (https://aicassindra.com/blogs/system_design/agent_side_effect_budget_per_recipient.html).

`budget.py` keeps per-recipient budgets for agent side effects in SQLite: a policy per effect kind (count and value limits over a sliding window), and `reserve`, `settle` and `release`. `reserve` counts existing reserved and settled effects and inserts the new reservation inside one `BEGIN IMMEDIATE` transaction, so concurrent agent runs cannot all pass the check. A repeated idempotency key returns the earlier reservation. `Decision.for_agent()` is what the model sees: the reason, the limit and when the next effect is allowed, without the reservation id. `naive_check_then_act` is the read-then-write version that loses the race.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: six reminder attempts for one customer with a limit of 2 per 24 h are allowed, replayed (same key), allowed, denied, denied (a different case for the same customer) and allowed after 25 h; goodwill points of 20, 15, 10 against a 30-point budget are allowed, denied, allowed; a released reservation does not count; eight concurrent runs granted 8 with the naive check and 2 with `reserve`.

## Limitations

SQLite and one machine. With PostgreSQL, lock a per-recipient budget row or use SERIALIZABLE with retries; keep network calls out of the transaction. All data is synthetic. Views are my own and do not represent any employer, past or present.
