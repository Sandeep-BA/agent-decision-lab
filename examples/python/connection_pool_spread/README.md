# connection_pool_spread

**Author: Sandeep Belgavi**

Companion to the guide *Kubernetes 1.38 client-go MinConnectionPoolSize: One HTTP/2 Connection Pins a Client to One API Server* on aicassindra.com
(https://aicassindra.com/blogs/distributed/kubernetes_1_38_client_go_min_connection_pool.html).

`pool_model.py` has two parts. The calculation gives the expected number of API servers a pool of N
connections reaches behind a random layer 4 balancer, and the probability that it reaches all of them. The
seeded simulation places each pool member on a random server, sends short requests to the less loaded of two
random members (power of two choices on in-flight count) and keeps long watches open, then reports the
busiest server's share of the client's in-flight work. It is a model, not a measurement of a cluster.

Files: pool_model.py, test_pool_model.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer; recorded with Python 3.13.5 on Windows 11. Standard library only.

## Run

```
python pool_model.py
python pool_model.py --seed 3
python -m unittest -v
```

## Expected output

With three servers and a pool of six, the default seed (11) reaches two servers and the busiest one ends
with 52 percent of in-flight work; a single connection gives 100 percent:

```
pool=6 {"placement": [1, 2, 1, 1, 2, 2], "backends_reached": 2, "final_inflight_per_backend": [0, 11, 12], "busiest_share_pct": 52, "peak_busiest_share_pct": 61}
```

## Tests

Six tests, all passing on Python 3.13.5: the coverage table matches the guide, the formula matches a Monte Carlo estimate, one connection puts everything on one server, the default seed result, the spread across seeds 1 to 5 (43 to 70 percent) and watches staying in flight.

## Limitations

- The balancer is modelled as uniform random placement per connection; real balancers may use least-connections or hashing.
- Requests have a fixed length; real request latencies vary widely.
- No connection churn: real pools reconnect on GOAWAY and errors, which reshuffles placement.
