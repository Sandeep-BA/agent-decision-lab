# Only the Owning Service May Write to an Event Topic: Broker Permissions and a Provenance Check Stop an Agent Publishing Facts

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Only the Owning Service May Write to an Event Topic: Broker Permissions and a Provenance Check Stop an Agent Publishing Facts* (https://aicassindra.com/blogs/system_design/agent_commands_not_domain_events.html).

`refunds.py` replays six refund proposals from a help-desk agent at Belgavi's Book Store through three configurations: the agent writing to the event topic, the same with per-topic writer permissions, and the agent sending commands. In design A the agent has a `publish_event` tool and the ledger pays whatever appears on `refund.events`. In design B the agent has a `request_refund` command tool; the refund service checks each command against current order state, records the outcome and only then emits `RefundIssued` or `RefundRejected` with a `causation_id`. A per-topic writer allowlist and a consumer-side event-shape check make design B enforceable. The broker is an in-memory list; no broker or model is involved.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install. No credentials are needed; `.env.example` lists the only optional setting, if any.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: design A pays all 6 proposals (131.49) and overpays 5 orders by 95.49 in total; with the topic allowlist all 6 publishes are refused; design B issues 1 refund (24.00), rejects an already-refunded order, an amount above what was paid and an unknown order, sends one 41-day-old delivery to a person (window 30 days) and suppresses a duplicate command.

## Limitations

An in-memory model of one service, one topic and one consumer. It does not show broker delivery guarantees, an outbox, or schema registries. All data is synthetic. Views are my own and do not represent any employer, past or present.
