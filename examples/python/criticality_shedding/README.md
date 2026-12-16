# criticality_shedding

**Author: Sandeep Belgavi**

Companion to the guide *Agent Traffic Needs Criticality Labels: Shed Background Work Before People* on aicassindra.com
(https://aicassindra.com/blogs/system_design/agent_traffic_criticality_load_shedding.html).

- `shedding_model.py` is a deterministic per-second model of one order-lookup service at Belgavi's Book Store with
  three callers: staff on the help-desk screens, an agent answering a customer in chat, and a background agent
  sweeping old cases. It compares shedding the same share from everyone with shedding by criticality, with and
  without agent retries, and with the client-side adaptive throttle described in the Google SRE book's chapter on
  handling overload: reject locally with probability `max(0, (requests - K * accepts) / (requests + 1))`, K = 2.
- `criticality.py` holds the labelling and admission helpers shown in the guide.

Files: shedding_model.py, criticality.py, test_shedding.py, recorded_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer, standard library only. Recorded with Python 3.13.5 on Windows 11. No credentials or network
are used; `.env.example` is empty on purpose.

## Run

```
python shedding_model.py
python -m unittest -v
```

## Expected results

Capacity 100 requests a second; staff send 70, the chat agent 10 and the background agent 50 (130 in total), for
60 seconds. From `recorded_output.txt`:

| Policy | Staff rejected | Chat agent rejected | Background agent sent | Backend sees |
| --- | --- | --- | --- | --- |
| Same share from everyone | 23.1% | 23.1% | 50.0/s | 130.0/s |
| Criticality | 0% | 0% | 50.0/s | 130.0/s |
| Same share, agents retry 3 times | 39.8% | 40.0% | 80.4/s | 166.4/s |
| Criticality, agents retry 3 times | 0% | 0% | 161.7/s | 241.7/s |
| Criticality, retries and client throttle | 0% | 0% | 43.6/s | 123.6/s |

Under criticality the background agent is accepted at 20 requests a second in every row; retries only add load.

## Tests

Eight tests, all passing on Python 3.13.5: each row above, no shedding under capacity, input validation, and the
labelling and admission helpers.

## Limitations

- Fluid model: fractional requests are carried between seconds and the throttle probability is applied as an
  expected fraction, not a random draw. Real systems are noisier.
- One backend, one capacity number. Real services shed on CPU, queue length or concurrency, often per replica.
- Retries happen exactly one second later with no backoff or jitter.
- Staff never retry in the model; people do, more slowly.
