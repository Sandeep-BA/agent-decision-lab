# Dapr 1.19.3 Topic Scope Audit

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Dapr 1.19.3 Closes Wildcard Subscriptions Past Protected Pub/Sub Topics* (https://aicassindra.com/blogs/security/dapr_1_19_3_wildcard_topic_scopes.html).

`example.py` reads a pub/sub component's `protectedTopics`, `allowedTopics` and `subscriptionScopes` and a list of subscriptions, and predicts which subscriptions the Dapr 1.19.3 rules refuse: wildcards on a component with protected topics unless the exact wildcard string is scoped to the app, and `topicsPattern` in subscription metadata on any restricted component. It also models the delivery filter for protected messages. It encodes the release notes; a running sidecar is the authority.

## Prerequisites

CPython 3.11 or newer (recorded with 3.13). Standard library only. No Dapr sidecar or broker is contacted.

## Commands

From this directory:

```text
python example.py                     # audit fixture.json; exit code 1 if anything would be refused
python example.py my-subscriptions.json
python example.py --write             # refresh expected.json
python -m unittest -v test_example.py
```

## Expected output

For the synthetic MQTT component: the ledger and the help desk's `cases/+` are unchanged; analytics' `refunds/+` and `#` are refused; a `topicsPattern` subscription is refused; and `cases/#` is refused because scopes match the exact string `cases/+`.

## Limitations

Collect subscriptions yourself, including programmatic and streaming subscriptions that appear in no manifest. Broker-specific wildcard semantics are not evaluated; any wildcard character triggers the rule, as in the release notes. All data is synthetic. Views are my own and do not represent any employer, past or present.

## Configuration

`.env.example` documents the settings; this example needs none.
