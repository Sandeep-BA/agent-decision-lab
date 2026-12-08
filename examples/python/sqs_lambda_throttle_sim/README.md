# sqs_lambda_throttle_sim

**Author: Sandeep Belgavi**

Companion to the guide *SQS to Lambda: Reserved Concurrency Throttles Can Send Good Messages to the DLQ* on
aicassindra.com (https://aicassindra.com/blogs/aws/lambda_sqs_reserved_vs_maximum_concurrency.html) and to the
interactive lab *SQS to Lambda: throttles, receive counts and the DLQ*.

A one-second tick model of an SQS queue, the Lambda event source mapping's pollers and a function with
reserved concurrency. It shows how throttled batches keep incrementing receive counts until healthy messages
reach the dead-letter queue, and how maximum concurrency on the event source mapping prevents it.

- `sim.py`: the model (a Python port of the lab's JavaScript model; same inputs give the same numbers).
- `scenarios.json`: six synthetic scenarios, a backlog of 1,500 help-desk case messages for Belgavi's Book Store.
- `expected_output.json`: output of `python demo.py`.
- `test_sim.py`: pins the output, checks conservation (processed + dead-lettered = messages) and input validation.

## Prerequisites

Python 3.11 or newer, standard library only. Tested with Python 3.13. Nothing here calls AWS.

## Run

```
python demo.py
python -m unittest -v
```

| Scenario | Outcome | Dead-lettered | Receives | Drained at |
| --- | --- | --- | --- | --- |
| reserved_5_only | good_messages_dead_lettered | 500 | 3,250 | 120 s |
| max_concurrency_5 | no_throttling | 0 | 1,500 | 180 s |
| max_receive_count_5 | throttled_but_delivered | 0 | 4,000 | 180 s |
| halve_backoff | throttled_but_delivered | 0 | 1,500 | 180 s |
| reserved_10_max_10 | no_throttling | 0 | 1,500 | 91 s |
| max_above_reserved | throttled_but_delivered (with a warning) | 0 | 1,500 | 180 s |

## Assumptions you should change

- Pollers start at 5 (documented) and grow by 5 per second while messages are queued (assumed; AWS documents
  growth of up to 300 concurrent invocations per minute). On a throttled second they back off by
  `backoff`: `minus_one`, `halve` or `none` (assumed; AWS does not document it). Results depend heavily on this.
- A throttled batch is held and retried until it has been invisible for `visibility_timeout`, then returns to
  the queue. A message whose receive count reached `max_receive_count` goes to the dead-letter queue on its next receive.

## Limitations

- All messages arrive at once; there is no arrival rate, batching window, FIFO queue, function error or
  account-level concurrency limit.
- It is an illustration of the documented mechanism, not a prediction for a real queue. No AWS account was used.
