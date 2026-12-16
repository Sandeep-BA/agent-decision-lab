# coordinated_omission

**Author: Sandeep Belgavi**

Companion to the guide *Coordinated Omission: Why a Load Test Reports One Slow Request for a Full Stall* on
aicassindra.com (https://aicassindra.com/blogs/observability/load_test_coordinated_omission.html).

- `co_probe.py` starts a local `ThreadingHTTPServer` that answers at once except between 5.0 and 6.0 seconds after
  start, when every request waits for the stall to end. It drives the server for 10 s at a target of 100 requests a
  second twice: closed loop over one keep-alive connection, timed from send; and open loop from a thread pool,
  timed from the scheduled send. It also back-fills the closed-loop result the way HdrHistogram's
  `recordValueWithExpectedInterval` does.
- `co_model.py` is a deterministic model of the same shape (2 ms service time, 1 s stall) with 1 or 10 closed-loop
  connections and an open loop.

Files: co_probe.py, co_model.py, test_coordinated_omission.py, recorded_probe_output.txt, recorded_probe.json,
recorded_model_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer, standard library only. Recorded with Python 3.13.5 on Windows 11. Everything runs on
127.0.0.1 with an ephemeral port; no credentials are used and `.env.example` is empty on purpose.

## Run

```
python co_model.py
python co_probe.py --json probe.json
python -m unittest -v
```

On Linux or macOS add `RUN_PROBE=1` before `python -m unittest -v` to include the 20 s live probe check; on Windows
PowerShell set `$env:RUN_PROBE = "1"` first.

## Expected results

One live probe run (`recorded_probe_output.txt`); your milliseconds will differ, the shape should not:

| Method | Samples | p50 ms | p99 ms | p99.9 ms | Over 100 ms |
| --- | --- | --- | --- | --- | --- |
| Closed loop, timed from send | 902 | 3.4 | 4.4 | 1003.9 | 1 |
| Same run, back-filled | 1001 | 3.5 | 903.9 | 993.9 | 91 |
| Open loop, timed from schedule | 1000 | 5.4 | 933.9 | 1026.3 | 94 |

Model (`recorded_model_output.txt`):

```
closed loop, 1 connection      sent   901 of 1000  p50/p99/p99.9/max from send 2.0/2.0/1002.0/1002.0 ms  corrected 2.0/902.0/1002.0/1002.0 ms
closed loop, 10 connections    sent   919 of 1000  p50/p99/p99.9/max from send 2.0/912.0/1002.0/1002.0 ms  corrected 2.0/902.0/1002.0/1002.0 ms
open loop (scheduled sends)    sent  1000 of 1000  p50/p99/p99.9/max from send 2.0/902.0/1002.0/1002.0 ms  corrected 2.0/902.0/1002.0/1002.0 ms
```

## Tests

Six model tests always run, all passing on Python 3.13.5: the three model shapes, the back-fill, the nearest-rank
percentile and input validation. The live probe check is skipped unless `RUN_PROBE=1`; it passed in 20.8 s on the
recording machine (closed loop under 960 samples and at most 3 slow, open loop 1,000 samples and at least 80 slow).

## Limitations

- One process acts as client and server on one machine; scheduling noise shows up in the milliseconds.
- The open loop uses a 256-thread pool. A longer stall at a higher rate needs a larger pool, or the generator becomes
  closed again.
- Back-filling assumes evenly spaced arrivals and cannot show extra queueing after the stall; it is an estimate.
- Python's `http.client` and the threading server add their own latency; treat absolute values as illustrative.
